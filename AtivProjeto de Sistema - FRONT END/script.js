/* Integracao FRONT END <-> API Flask <-> MariaDB (EstudosBiblicos).
 * Todo botao do index.html dispara uma chamada real a API.
 * API base: http://127.0.0.1:5000  (rode: python api.py na pasta BACKEND)
 */

const CONFIG = {
    apiBase: "http://127.0.0.1:5000",
    usuarioPadraoId: 1,
};

// Sessão simples (demo): sem login, usa o usuário padrão. O login
// opcional (ver tela "Acesso") troca estes valores em runtime.
let USUARIO_ID = CONFIG.usuarioPadraoId;
let USUARIO_NOME = null;

let LIVROS_CACHE = [];
let TEMAS_CACHE = null;
let PESSOAS_CACHE = null;
let FILTROS_PREENCHIDOS = false;
let VERSICULO_ATUAL = null;
let EDICAO_ANOTACAO_ID = null;
let TOAST_TIMER = null;

(function restaurarSessao() {
    try {
        const salvo = JSON.parse(sessionStorage.getItem("eb_usuario") || "null");
        if (salvo && salvo.id) {
            USUARIO_ID = salvo.id;
            USUARIO_NOME = salvo.nome || null;
        }
    } catch (erro) { /* sem sessão salva: mantém o padrão */ }
})();

/* ---------------- util ---------------- */

async function apiGet(caminho) {
    const resposta = await fetch(CONFIG.apiBase + caminho);
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) {
        throw new Error(dados.erro || ("Erro HTTP " + resposta.status));
    }
    return dados;
}

async function apiEnviar(caminho, metodo, corpo) {
    const resposta = await fetch(CONFIG.apiBase + caminho, {
        method: metodo,
        headers: { "Content-Type": "application/json" },
        body: corpo ? JSON.stringify(corpo) : undefined,
    });
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) {
        throw new Error(dados.erro || ("Erro HTTP " + resposta.status));
    }
    return dados;
}

/* Monta um cartão padrão (título + parágrafos + botões de ação).
 * botoes: [{ rotulo, aoClicar }] — todo texto via textContent (sem HTML). */
function criarCard(titulo, paragrafos, botoes) {
    const card = document.createElement("article");
    const h = document.createElement("h3");
    h.textContent = titulo;
    card.appendChild(h);
    (paragrafos || []).forEach(function (texto) {
        const p = document.createElement("p");
        p.textContent = texto;
        card.appendChild(p);
    });
    (botoes || []).forEach(function (cfg) {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = cfg.rotulo;
        b.addEventListener("click", cfg.aoClicar);
        card.appendChild(b);
    });
    return card;
}

/* Mensagem de erro dentro de um contêiner (textContent, sem innerHTML). */
function mostrarErroEm(elemento, mensagem) {
    if (!elemento) return;
    elemento.innerHTML = "";
    const p = document.createElement("p");
    p.textContent = mensagem;
    elemento.appendChild(p);
}

/* Aviso transitório não bloqueante (substitui alert()). */
function mostrarToast(mensagem) {
    const toast = document.getElementById("toast");
    if (!toast) return;
    toast.textContent = mensagem;
    toast.hidden = false;
    if (TOAST_TIMER) clearTimeout(TOAST_TIMER);
    TOAST_TIMER = setTimeout(function () { toast.hidden = true; }, 3500);
}

function mostrarConteudo(id) {
    const conteudos = document.querySelectorAll(".view");
    conteudos.forEach(function (conteudo) {
        conteudo.classList.remove("active");
    });
    const conteudoSelecionado = document.getElementById(id);
    if (conteudoSelecionado) {
        conteudoSelecionado.classList.add("active");
    }
    // Toda troca de tela recarrega os dados da API (integracao por clique).
    if (id === "view-books") carregarLivros();
    if (id === "view-themes") carregarTemas();
    if (id === "view-people") carregarPersonagens();
    if (id === "view-favorites") carregarFavoritos();
    if (id === "view-notes") carregarAnotacoes();
    if (id === "view-history") carregarHistorico();
    if (id === "view-home") carregarInicio();
    if (id === "view-access") atualizarAcesso();
}

/* ---------------- INICIO ---------------- */

async function carregarInicio() {
    await Promise.allSettled([carregarDestaque(), carregarContinueEstudos()]);
}

async function carregarDestaque() {
    const textoEl = document.getElementById("featured-verse-text");
    const refEl = document.getElementById("featured-verse-ref");
    if (!textoEl) return;
    try {
        // Gênesis 1:1 = primeiro versículo do banco (ID 1 após popular).
        const v = await apiGet("/versiculos/1");
        textoEl.textContent = v.texto;
        if (refEl) refEl.textContent = "Referência: " + v.referencia;
    } catch (erro) {
        textoEl.textContent = "API offline: inicie o backend (python api.py).";
        if (refEl) refEl.textContent = "Referência: —";
    }
}

async function carregarContinueEstudos() {
    const el = document.getElementById("continue-content");
    if (!el) return;
    try {
        const itens = await apiGet("/historico?usuario_id=" + USUARIO_ID + "&limite=3");
        if (!itens.length) {
            el.textContent = "Nenhum acesso ainda. Abra um versículo para começar.";
            return;
        }
        el.innerHTML = "";
        const acoes = document.createElement("div");
        acoes.className = "result-actions";
        itens.forEach(function (h) {
            const b = document.createElement("button");
            b.type = "button";
            b.textContent = h.versiculo.referencia + " — continuar";
            b.addEventListener("click", function () {
                abrirVersiculo(h.versiculo.versiculo_id);
            });
            acoes.appendChild(b);
        });
        el.appendChild(acoes);
    } catch (erro) {
        el.textContent = "Histórico indisponível (API offline?).";
    }
}

/* ---------------- LIVROS / CAPITULOS / VERSICULOS ---------------- */

function renderizarLivros(livros) {
    const selectLivros = document.getElementById("book-select");
    if (!selectLivros) return;
    LIVROS_CACHE = livros;
    selectLivros.innerHTML = "";
    const opcaoInicial = document.createElement("option");
    opcaoInicial.value = "";
    opcaoInicial.textContent = "Escolha um livro";
    selectLivros.appendChild(opcaoInicial);
    livros.forEach(function (livro) {
        const opcao = document.createElement("option");
        opcao.value = livro.id;
        opcao.textContent = livro.nome;
        selectLivros.appendChild(opcao);
    });
}

/* Limpa capítulos/versículos para não exibir dados de outro livro. */
function limparGradesLivros() {
    const grade = document.getElementById("chapter-grid");
    const versos = document.getElementById("verse-grid");
    const detalhe = document.getElementById("verse-detail");
    if (grade) grade.innerHTML = "";
    if (versos) versos.innerHTML = "";
    if (detalhe) detalhe.innerHTML = "";
    const vazio = document.getElementById("books-empty");
    if (vazio) {
        vazio.style.display = "";
        vazio.textContent = "Escolha um livro para começar. Dados vindos do banco.";
    }
}

async function carregarLivros(forcar) {
    const selectLivros = document.getElementById("book-select");
    if (!selectLivros) return;
    try {
        if (!forcar && LIVROS_CACHE.length) {
            renderizarLivros(LIVROS_CACHE);
        } else {
            renderizarLivros(await apiGet("/livros"));
        }
        if (!FILTROS_PREENCHIDOS || forcar) {
            preencherFiltroLivros(document.getElementById("filter-book"));
            preencherFiltroLivros(document.getElementById("history-filter"));
            FILTROS_PREENCHIDOS = true;
            atualizarFiltroCapitulos();
        }
    } catch (erro) {
        console.warn("API offline:", erro);
        selectLivros.innerHTML = '<option value="">API offline — inicie o backend</option>';
    }
    limparGradesLivros();
}

/* Preenche um filtro de livros a partir do cache (mantém "Todos..."). */
function preencherFiltroLivros(select) {
    if (!select || !LIVROS_CACHE.length) return;
    const primeira = (select.options.length && select.options[0].value === "")
        ? select.options[0].textContent : "Todos os livros";
    const atual = select.value;
    select.innerHTML = "";
    const todos = document.createElement("option");
    todos.value = "";
    todos.textContent = primeira;
    select.appendChild(todos);
    LIVROS_CACHE.forEach(function (livro) {
        const opcao = document.createElement("option");
        opcao.value = livro.nome;
        opcao.textContent = livro.nome;
        select.appendChild(opcao);
    });
    select.value = atual;
}

/* Capítulos do livro filtrado (ou 1–50 quando nenhum livro escolhido). */
async function atualizarFiltroCapitulos() {
    const filtroLivro = document.getElementById("filter-book");
    const filtroCap = document.getElementById("filter-chapter");
    if (!filtroCap) return;
    const nomeLivro = filtroLivro ? filtroLivro.value : "";
    let numeros = [];
    const livro = LIVROS_CACHE.find(function (l) { return l.nome === nomeLivro; });
    if (livro) {
        try {
            const caps = await apiGet("/livros/" + livro.id + "/capitulos");
            numeros = caps.map(function (c) { return c.numero; });
        } catch (erro) { numeros = []; }
    } else {
        for (let n = 1; n <= 50; n++) numeros.push(n);
    }
    const atual = filtroCap.value;
    filtroCap.innerHTML = "";
    const todos = document.createElement("option");
    todos.value = "";
    todos.textContent = "Todos";
    filtroCap.appendChild(todos);
    numeros.forEach(function (n) {
        const opcao = document.createElement("option");
        opcao.value = String(n);
        opcao.textContent = String(n);
        filtroCap.appendChild(opcao);
    });
    filtroCap.value = atual;
}

async function carregarCapitulos(livroId) {
    const grade = document.getElementById("chapter-grid");
    const versos = document.getElementById("verse-grid");
    const detalhe = document.getElementById("verse-detail");
    if (versos) versos.innerHTML = "";
    if (detalhe) detalhe.innerHTML = "";
    if (!grade) return;
    if (!livroId) {
        grade.innerHTML = "";
        return;
    }
    grade.innerHTML = "<p>Carregando capítulos...</p>";
    try {
        const capitulos = await apiGet("/livros/" + livroId + "/capitulos");
        grade.innerHTML = "";
        capitulos.forEach(function (cap) {
            const b = document.createElement("button");
            b.type = "button";
            b.textContent = cap.numero;
            b.setAttribute("aria-label", "Capítulo " + cap.numero);
            b.addEventListener("click", function (e) {
                grade.querySelectorAll("button").forEach(function (x) {
                    x.classList.remove("selected");
                });
                e.currentTarget.classList.add("selected");
                carregarVersiculos(cap.id, cap.numero);
            });
            grade.appendChild(b);
        });
        const vazio = document.getElementById("books-empty");
        if (vazio) vazio.style.display = "none";
    } catch (erro) {
        mostrarErroEm(grade, "Não foi possível carregar os capítulos (" + erro.message + ").");
    }
}

async function carregarVersiculos(capituloId, numeroCapitulo) {
    const grade = document.getElementById("verse-grid");
    const detalhe = document.getElementById("verse-detail");
    if (detalhe) detalhe.innerHTML = "";
    if (!grade) return;
    grade.innerHTML = "<p>Carregando versículos...</p>";
    try {
        const versiculos = await apiGet("/capitulos/" + capituloId + "/versiculos");
        grade.innerHTML = "";
        versiculos.forEach(function (v) {
            const b = document.createElement("button");
            b.type = "button";
            b.textContent = numeroCapitulo + ":" + v.numero;
            b.title = v.texto.slice(0, 80);
            b.addEventListener("click", function (e) {
                grade.querySelectorAll("button").forEach(function (x) {
                    x.classList.remove("selected");
                });
                e.currentTarget.classList.add("selected");
                abrirVersiculo(v.id);
            });
            grade.appendChild(b);
        });
    } catch (erro) {
        mostrarErroEm(grade, "Não foi possível carregar os versículos (" + erro.message + ").");
    }
}

async function abrirVersiculo(versiculoId) {
    const detalhe = document.getElementById("verse-detail");
    try {
        const v = await apiGet("/versiculos/" + versiculoId);
        VERSICULO_ATUAL = v;
        if (detalhe) {
            detalhe.innerHTML = "";
            const ref = document.createElement("h3");
            ref.textContent = v.referencia;
            const txt = document.createElement("p");
            txt.textContent = v.texto;
            const acoes = document.createElement("div");
            acoes.className = "result-actions";
            const btnFav = document.createElement("button");
            btnFav.type = "button";
            btnFav.textContent = "Favoritar";
            btnFav.addEventListener("click", function () {
                favoritarVersiculo(v.versiculo_id);
            });
            const btnNota = document.createElement("button");
            btnNota.type = "button";
            btnNota.textContent = "Anotar";
            btnNota.addEventListener("click", function () {
                mostrarConteudo("view-notes");
                const refInput = document.getElementById("note-reference");
                if (refInput) refInput.value = v.referencia;
                const conteudo = document.getElementById("note-content");
                if (conteudo) conteudo.focus();
            });
            acoes.appendChild(btnFav);
            acoes.appendChild(btnNota);
            detalhe.appendChild(ref);
            detalhe.appendChild(txt);
            detalhe.appendChild(acoes);
        }
        // Todo versículo aberto registra histórico (POST /historico).
        await apiEnviar("/historico", "POST", {
            usuario_id: USUARIO_ID,
            versiculo_id: v.versiculo_id,
        }).catch(function () { /* ignora se falhar */ });
        carregarContinueEstudos();
    } catch (erro) {
        if (detalhe) detalhe.textContent = "Versículo indisponível (" + erro.message + ").";
    }
}

/* ---------------- PESQUISA ---------------- */

async function pesquisarVersiculos(termo, filtroLivro, filtroCapitulo) {
    const resumo = document.getElementById("search-summary");
    const lista = document.getElementById("search-results");
    if (!lista) return;
    if (!termo) {
        if (resumo) resumo.textContent = "Digite uma palavra ou referência.";
        lista.innerHTML = "";
        return;
    }
    lista.innerHTML = "<p>Pesquisando...</p>";
    try {
        let caminho = "/pesquisa/versiculos?q=" + encodeURIComponent(termo) + "&limite=50";
        if (filtroLivro) caminho += "&livro=" + encodeURIComponent(filtroLivro);
        if (filtroCapitulo) caminho += "&capitulo=" + encodeURIComponent(filtroCapitulo);
        const dados = await apiGet(caminho);
        const resultados = dados.resultados || [];
        if (resumo) resumo.textContent = resultados.length + " resultado(s) para \"" + termo + "\".";
        lista.innerHTML = "";
        resultados.forEach(function (r) {
            lista.appendChild(criarCard(r.referencia, [r.texto], [
                {
                    rotulo: "Abrir",
                    aoClicar: function () {
                        mostrarConteudo("view-books");
                        abrirVersiculo(r.versiculo_id);
                    },
                },
                {
                    rotulo: "Favoritar",
                    aoClicar: function () {
                        favoritarVersiculo(r.versiculo_id);
                    },
                },
            ]));
        });
        if (!resultados.length) lista.innerHTML = "<p>Nenhum resultado.</p>";
    } catch (erro) {
        if (resumo) resumo.textContent = "Pesquisa indisponível (" + erro.message + ").";
        lista.innerHTML = "";
    }
}

/* ---------------- TEMAS ---------------- */

function renderizarTemas(temas) {
    const lista = document.getElementById("themes-list");
    const status = document.getElementById("themes-status");
    if (!lista) return;
    lista.innerHTML = "";
    if (status) status.textContent = temas.length + " tema(s) vindos do banco.";
    if (!temas.length) {
        lista.innerHTML = "<p>Nenhum tema cadastrado. No backend, rode: "
            + "python relacionar_temas_versiculos.py</p>";
        return;
    }
    temas.forEach(function (t) {
        lista.appendChild(criarCard(t.nome, [t.total_versiculos + " versículo(s) vinculado(s)."], [
            {
                rotulo: "Ver versículos",
                aoClicar: function () { carregarVersiculosTema(t.id); },
            },
        ]));
    });
}

async function carregarTemas(forcar) {
    const lista = document.getElementById("themes-list");
    if (!lista) return;
    if (!forcar && TEMAS_CACHE) {
        renderizarTemas(TEMAS_CACHE);
        return;
    }
    lista.innerHTML = "<p>Carregando temas...</p>";
    try {
        TEMAS_CACHE = await apiGet("/temas");
        renderizarTemas(TEMAS_CACHE);
    } catch (erro) {
        lista.innerHTML = "";
        const status = document.getElementById("themes-status");
        if (status) status.textContent = "Temas indisponíveis (" + erro.message + ").";
    }
}

async function carregarVersiculosTema(temaId) {
    const box = document.getElementById("theme-verses");
    if (!box) return;
    box.innerHTML = "<p>Carregando versículos do tema...</p>";
    try {
        const dados = await apiGet("/temas/" + temaId + "/versiculos");
        box.innerHTML = "";
        const h = document.createElement("h3");
        h.textContent = dados.nome + " (" + dados.total + ")";
        box.appendChild(h);
        dados.versiculos.forEach(function (v) {
            box.appendChild(criarCard(v.referencia, [v.texto], [
                {
                    rotulo: "Favoritar " + v.referencia,
                    aoClicar: function () { favoritarVersiculo(v.versiculo_id); },
                },
            ]));
        });
    } catch (erro) {
        mostrarErroEm(box, "Não foi possível carregar (" + erro.message + ").");
    }
}

/* ---------------- PERSONAGENS ---------------- */

function renderizarPersonagens(pessoas) {
    const lista = document.getElementById("people-list");
    const status = document.getElementById("people-status");
    if (!lista) return;
    lista.innerHTML = "";
    if (status) status.textContent = pessoas.length + " personagem(ns) vindos do banco.";
    if (!pessoas.length) {
        lista.innerHTML = "<p>Nenhum personagem cadastrado. No backend, rode: "
            + "python relacionar_personagens_capitulos.py</p>";
        return;
    }
    pessoas.forEach(function (p) {
        lista.appendChild(criarCard(p.nome, [p.descricao || "Sem descrição."], [
            {
                rotulo: "Ver detalhes",
                aoClicar: function () { carregarPersonagem(p.id); },
            },
        ]));
    });
}

async function carregarPersonagens(forcar) {
    const lista = document.getElementById("people-list");
    if (!lista) return;
    if (!forcar && PESSOAS_CACHE) {
        renderizarPersonagens(PESSOAS_CACHE);
        return;
    }
    lista.innerHTML = "<p>Carregando personagens...</p>";
    try {
        PESSOAS_CACHE = await apiGet("/personagens");
        renderizarPersonagens(PESSOAS_CACHE);
    } catch (erro) {
        lista.innerHTML = "";
        const status = document.getElementById("people-status");
        if (status) status.textContent = "Personagens indisponíveis (" + erro.message + ").";
    }
}

async function carregarPersonagem(id) {
    const box = document.getElementById("person-detail");
    if (!box) return;
    box.innerHTML = "<p>Carregando...</p>";
    try {
        const p = await apiGet("/personagens/" + id);
        box.innerHTML = "";
        const h = document.createElement("h3");
        h.textContent = p.nome;
        const d = document.createElement("p");
        d.textContent = p.descricao || "";
        box.appendChild(h);
        box.appendChild(d);
        if (p.apresentacao) {
            const r = document.createElement("p");
            r.textContent = "Apresentado em: " + p.apresentacao.referencia;
            box.appendChild(r);
        }
    } catch (erro) {
        mostrarErroEm(box, "Não foi possível carregar (" + erro.message + ").");
    }
}

/* ---------------- FAVORITOS ---------------- */

async function favoritarVersiculo(versiculoId) {
    try {
        await apiEnviar("/favoritos", "POST", {
            usuario_id: USUARIO_ID,
            versiculo_id: versiculoId,
        });
        mostrarToast("Versículo favoritado!");
        carregarFavoritos();
    } catch (erro) {
        mostrarToast("Não foi possível favoritar: " + erro.message);
    }
}

async function carregarFavoritos() {
    const lista = document.getElementById("favorite-list");
    const status = document.getElementById("favorites-status");
    if (!lista) return;
    lista.innerHTML = "<p>Carregando favoritos...</p>";
    try {
        const itens = await apiGet("/favoritos?usuario_id=" + USUARIO_ID);
        lista.innerHTML = "";
        if (status) status.textContent = itens.length + " favorito(s) no banco.";
        if (!itens.length) {
            lista.innerHTML = "<p>Nenhum favorito ainda. Abra um versículo e clique em Favoritar.</p>";
            return;
        }
        itens.forEach(function (f) {
            lista.appendChild(criarCard(f.versiculo.referencia, [f.versiculo.texto], [
                {
                    rotulo: "Abrir",
                    aoClicar: function () {
                        mostrarConteudo("view-books");
                        abrirVersiculo(f.versiculo.versiculo_id);
                    },
                },
                {
                    rotulo: "Remover",
                    aoClicar: async function () {
                        try {
                            await apiEnviar("/favoritos/" + f.id, "DELETE");
                            carregarFavoritos();
                        } catch (erro) {
                            mostrarToast("Erro ao remover: " + erro.message);
                        }
                    },
                },
            ]));
        });
    } catch (erro) {
        lista.innerHTML = "";
        if (status) status.textContent = "Favoritos indisponíveis (" + erro.message + ").";
    }
}

/* ---------------- ANOTACOES ---------------- */

function referenciaParaVersiculoId(referencia) {
    // Aceita "Gênesis 1:1" — resolve via pesquisa na API quando for salvar.
    return (referencia || "").trim();
}

async function resolverVersiculoId(referencia) {
    const termo = referenciaParaVersiculoId(referencia);
    if (!termo) throw new Error("Informe a referência (Ex.: Gênesis 1:1).");
    // Tenta interpretar "Livro Capítulo:Verso".
    const m = termo.match(/(.+?)\s+(\d+)\s*:\s*(\d+)/);
    if (m) {
        const livroNome = m[1].trim();
        const cap = m[2];
        const ver = m[3];
        // Busca o livro, depois o capítulo, depois o versículo (3 chamadas API).
        const livros = LIVROS_CACHE.length ? LIVROS_CACHE : await apiGet("/livros");
        const livro = livros.find(function (l) {
            return l.nome.toLowerCase() === livroNome.toLowerCase();
        });
        if (!livro) throw new Error("Livro não encontrado: " + livroNome);
        const caps = await apiGet("/livros/" + livro.id + "/capitulos");
        const capObj = caps.find(function (c) { return String(c.numero) === String(cap); });
        if (!capObj) throw new Error("Capítulo não encontrado: " + cap);
        const vers = await apiGet("/capitulos/" + capObj.id + "/versiculos");
        const verObj = vers.find(function (x) { return String(x.numero) === String(ver); });
        if (!verObj) throw new Error("Versículo não encontrado: " + ver);
        return verObj.id;
    }
    // Sem padrão "1:1": usa a pesquisa textual e pega o 1º resultado.
    const dados = await apiGet("/pesquisa/versiculos?q=" + encodeURIComponent(termo) + "&limite=1");
    if (!dados.resultados.length) throw new Error("Nenhum versículo para: " + termo);
    return dados.resultados[0].versiculo_id;
}

async function salvarAnotacao(e) {
    if (e) e.preventDefault();
    const status = document.getElementById("note-status");
    const titulo = (document.getElementById("note-title").value || "").trim();
    const referencia = (document.getElementById("note-reference").value || "").trim();
    const conteudo = (document.getElementById("note-content").value || "").trim();
    if (!conteudo) {
        if (status) status.textContent = "Escreva o conteúdo da anotação.";
        return;
    }
    if (status) status.textContent = "Salvando...";
    try {
        if (EDICAO_ANOTACAO_ID) {
            await apiEnviar("/anotacoes/" + EDICAO_ANOTACAO_ID, "PUT", {
                texto: (titulo ? "[" + titulo + "] " : "") + conteudo,
            });
            if (status) status.textContent = "Anotação atualizada!";
        } else {
            let versiculoId = null;
            if (referencia) {
                versiculoId = await resolverVersiculoId(referencia);
            } else if (VERSICULO_ATUAL) {
                versiculoId = VERSICULO_ATUAL.versiculo_id;
            } else {
                if (status) status.textContent = "Informe a referência (Ex.: Gênesis 1:1) ou abra um versículo.";
                return;
            }
            await apiEnviar("/anotacoes", "POST", {
                usuario_id: USUARIO_ID,
                versiculo_id: versiculoId,
                texto: (titulo ? "[" + titulo + "] " : "") + conteudo,
            });
            if (status) status.textContent = "Anotação salva no banco!";
        }
        EDICAO_ANOTACAO_ID = null;
        document.getElementById("note-form").reset();
        carregarAnotacoes();
    } catch (erro) {
        if (status) status.textContent = "Erro ao salvar: " + erro.message;
    }
}

async function carregarAnotacoes() {
    const lista = document.getElementById("notes-list");
    if (!lista) return;
    lista.innerHTML = "<p>Carregando anotações...</p>";
    try {
        const itens = await apiGet("/anotacoes?usuario_id=" + USUARIO_ID);
        lista.innerHTML = "";
        if (!itens.length) {
            lista.innerHTML = "<p>Nenhuma anotação ainda.</p>";
            return;
        }
        itens.forEach(function (a) {
            lista.appendChild(criarCard(a.versiculo.referencia, [a.texto], [
                {
                    rotulo: "Editar",
                    aoClicar: function () {
                        EDICAO_ANOTACAO_ID = a.id;
                        document.getElementById("note-reference").value = a.versiculo.referencia;
                        document.getElementById("note-content").value = a.texto;
                        document.getElementById("note-status").textContent = "Editando anotação #" + a.id;
                    },
                },
                {
                    rotulo: "Excluir",
                    aoClicar: async function () {
                        try {
                            await apiEnviar("/anotacoes/" + a.id, "DELETE");
                            carregarAnotacoes();
                        } catch (erro) {
                            mostrarToast("Erro ao excluir: " + erro.message);
                        }
                    },
                },
            ]));
        });
    } catch (erro) {
        mostrarErroEm(lista, "Anotações indisponíveis (" + erro.message + ").");
    }
}

/* ---------------- HISTORICO ---------------- */

async function carregarHistorico() {
    const lista = document.getElementById("history-list");
    const status = document.getElementById("history-status");
    const filtro = document.getElementById("history-filter");
    if (!lista) return;
    lista.innerHTML = "<p>Carregando histórico...</p>";
    try {
        const itens = await apiGet("/historico?usuario_id=" + USUARIO_ID + "&limite=50");
        let filtrados = itens;
        const livroFiltro = filtro ? filtro.value : "";
        if (livroFiltro) {
            filtrados = itens.filter(function (h) { return h.versiculo.livro === livroFiltro; });
        }
        if (status) status.textContent = filtrados.length + " acesso(s) registrados no banco.";
        lista.innerHTML = "";
        if (!filtrados.length) {
            lista.innerHTML = "<p>Nenhum acesso registrado.</p>";
            return;
        }
        filtrados.forEach(function (h) {
            lista.appendChild(criarCard(h.versiculo.referencia, [h.versiculo.texto, h.data_acesso], [
                {
                    rotulo: "Abrir novamente",
                    aoClicar: function () {
                        mostrarConteudo("view-books");
                        abrirVersiculo(h.versiculo.versiculo_id);
                    },
                },
            ]));
        });
    } catch (erro) {
        lista.innerHTML = "";
        if (status) status.textContent = "Histórico indisponível (" + erro.message + ").";
    }
}

/* ---------------- ACESSO ---------------- */

function salvarSessao() {
    try {
        if (USUARIO_NOME) {
            sessionStorage.setItem("eb_usuario", JSON.stringify({ id: USUARIO_ID, nome: USUARIO_NOME }));
        } else {
            sessionStorage.removeItem("eb_usuario");
        }
    } catch (erro) { /* armazenamento indisponível: segue sem persistir */ }
}

function atualizarAcesso() {
    const status = document.getElementById("access-status");
    const sair = document.getElementById("access-logout");
    if (sair) sair.hidden = !USUARIO_NOME;
    if (!status) return;
    if (USUARIO_NOME) {
        status.textContent = "Conectado como " + USUARIO_NOME + " (id " + USUARIO_ID + ").";
    } else {
        status.textContent = "Usando o usuário padrão (id " + USUARIO_ID + "). Entre para separar seus dados.";
    }
}

function recarregarTelaAtual() {
    const atual = document.querySelector(".view.active");
    if (atual) mostrarConteudo(atual.id);
}

async function entrar(e) {
    if (e) e.preventDefault();
    const status = document.getElementById("access-status");
    const nome = (document.getElementById("access-name").value || "").trim();
    const senha = document.getElementById("access-pass").value || "";
    if (!nome || !senha) {
        if (status) status.textContent = "Informe nome e senha.";
        return;
    }
    if (status) status.textContent = "Entrando...";
    try {
        const u = await apiEnviar("/login", "POST", { nome: nome, senha: senha });
        USUARIO_ID = u.id;
        USUARIO_NOME = u.nome;
        salvarSessao();
        document.getElementById("access-form").reset();
        mostrarToast("Bem-vindo, " + u.nome + "!");
        recarregarTelaAtual();
    } catch (erro) {
        if (status) status.textContent = "Não foi possível entrar: " + erro.message;
    }
}

function sair() {
    USUARIO_ID = CONFIG.usuarioPadraoId;
    USUARIO_NOME = null;
    salvarSessao();
    mostrarToast("Sessão encerrada.");
    recarregarTelaAtual();
}

/* ---------------- STATUS DA API ---------------- */

async function verificarApi() {
    const banner = document.getElementById("api-status");
    if (!banner) return;
    try {
        await apiGet("/");
        banner.hidden = true;
    } catch (erro) {
        banner.hidden = false;
        banner.textContent = "Backend desligado: na pasta BACKEND, rode python api.py "
            + "(com o MariaDB ligado) e recarregue a página.";
    }
}

/* ---------------- wiring: todo clique chama a API ---------------- */

document.addEventListener("DOMContentLoaded", function () {
    // Menu mobile (front puro).
    const toggle = document.getElementById("menu-toggle");
    const sidebar = document.getElementById("sidebar");
    if (toggle && sidebar) {
        toggle.addEventListener("click", function () {
            const aberto = sidebar.classList.toggle("open");
            toggle.setAttribute("aria-expanded", aberto ? "true" : "false");
        });
    }

    // Sidebar (alguns botoes usam onclick, outros data-view): garante integracao.
    document.querySelectorAll("#sidebar button[data-view]").forEach(function (btn) {
        btn.addEventListener("click", function () {
            mostrarConteudo("view-" + btn.getAttribute("data-view"));
            if (sidebar) sidebar.classList.remove("open");
            if (toggle) toggle.setAttribute("aria-expanded", "false");
        });
    });

    // Botoes "Explorar livro" (home) -> API.
    document.querySelectorAll("[data-open-book]").forEach(function (btn) {
        btn.addEventListener("click", async function () {
            mostrarConteudo("view-books");
            const nome = btn.getAttribute("data-open-book");
            try {
                const livros = LIVROS_CACHE.length ? LIVROS_CACHE : await apiGet("/livros");
                LIVROS_CACHE = livros;
                const livro = livros.find(function (l) { return l.nome === nome; });
                if (livro) {
                    document.getElementById("book-select").value = livro.id;
                    carregarCapitulos(livro.id);
                } else {
                    mostrarToast("Livro não encontrado no banco: " + nome);
                }
            } catch (erro) {
                console.warn("API offline:", erro);
            }
        });
    });

    // Atalhos da home (data-view) -> troca de tela + API.
    document.querySelectorAll("#view-home button[data-view]").forEach(function (btn) {
        btn.addEventListener("click", function () {
            mostrarConteudo("view-" + btn.getAttribute("data-view"));
        });
    });

    // Busca da home -> leva para a pesquisa e executa na API.
    const homeForm = document.getElementById("home-search-form");
    if (homeForm) {
        homeForm.addEventListener("submit", function (e) {
            e.preventDefault();
            const termo = document.getElementById("home-search").value.trim();
            mostrarConteudo("view-search");
            document.getElementById("search-query").value = termo;
            pesquisarVersiculos(termo, "", "");
        });
    }

    // Livros -> capítulos -> versículos (API a cada passo).
    const selectLivro = document.getElementById("book-select");
    if (selectLivro) {
        selectLivro.addEventListener("change", function () {
            carregarCapitulos(selectLivro.value);
        });
    }

    // Pesquisa com filtros.
    const searchForm = document.getElementById("search-form");
    if (searchForm) {
        searchForm.addEventListener("submit", function (e) {
            e.preventDefault();
            pesquisarVersiculos(
                document.getElementById("search-query").value.trim(),
                document.getElementById("filter-book").value,
                document.getElementById("filter-chapter").value
            );
        });
    }

    // Favoritos: botao atualizar.
    const favReload = document.getElementById("favorites-reload");
    if (favReload) favReload.addEventListener("click", function () { carregarFavoritos(); });

    // Temas e personagens: botoes atualizar (forçam nova leitura da API).
    const temasReload = document.getElementById("themes-reload");
    if (temasReload) temasReload.addEventListener("click", function () { carregarTemas(true); });
    const pessoasReload = document.getElementById("people-reload");
    if (pessoasReload) pessoasReload.addEventListener("click", function () { carregarPersonagens(true); });

    // Filtro de livro -> recarrega as opções de capítulo.
    const filtroLivro = document.getElementById("filter-book");
    if (filtroLivro) filtroLivro.addEventListener("change", atualizarFiltroCapitulos);

    // Anotações: salvar + cancelar.
    const noteForm = document.getElementById("note-form");
    if (noteForm) noteForm.addEventListener("submit", salvarAnotacao);
    const noteCancel = document.getElementById("note-cancel");
    if (noteCancel) {
        noteCancel.addEventListener("click", function () {
            EDICAO_ANOTACAO_ID = null;
            noteForm.reset();
            document.getElementById("note-status").textContent = "Edição cancelada.";
        });
    }

    // Histórico: filtro + atualizar.
    const histFilter = document.getElementById("history-filter");
    if (histFilter) histFilter.addEventListener("change", carregarHistorico);
    const histReload = document.getElementById("history-reload");
    if (histReload) histReload.addEventListener("click", carregarHistorico);

    // Acesso: entrar + sair.
    const accessForm = document.getElementById("access-form");
    if (accessForm) accessForm.addEventListener("submit", entrar);
    const accessLogout = document.getElementById("access-logout");
    if (accessLogout) accessLogout.addEventListener("click", sair);

    // Carga inicial: home + livros (2 integrações imediatas).
    verificarApi();
    carregarInicio();
    carregarLivros();

    // Ícones Lucide do cabeçalho (só se o CDN carregou).
    if (window.lucide) {
        lucide.createIcons();
        document.body.classList.add("icons-ok");
    }

    // Filtro ao vivo dos livros na home + mensagem "sem resultados".
    const homeSearch = document.getElementById("home-search");
    const homeNoResults = document.getElementById("home-no-results");
    if (homeSearch && homeNoResults) {
        homeSearch.addEventListener("input", function () {
            const termo = homeSearch.value.trim().toLowerCase();
            let visiveis = 0;
            document.querySelectorAll("#home-books article").forEach(function (card) {
                const nome = (card.getAttribute("data-book") || "").toLowerCase();
                const mostra = !termo || nome.includes(termo);
                card.style.display = mostra ? "" : "none";
                if (mostra) visiveis++;
            });
            homeNoResults.hidden = visiveis > 0;
        });
    }
});
