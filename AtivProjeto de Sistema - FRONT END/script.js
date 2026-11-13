/* Integracao FRONT END <-> API Flask <-> MariaDB (EstudosBiblicos).
 * Todo botao do index.html dispara uma chamada real a API.
 * API base: http://127.0.0.1:5000  (rode: python api.py na pasta BACKEND)
 */

const API_BASE = "http://127.0.0.1:5000";
const USUARIO_ID = 1;

let LIVROS_CACHE = [];
let CAPITULOS_CACHE = [];
let VERSICULO_ATUAL = null;
let EDICAO_ANOTACAO_ID = null;

/* ---------------- util ---------------- */

async function apiGet(caminho) {
    const resposta = await fetch(API_BASE + caminho);
    const dados = await resposta.json().catch(() => ({}));
    if (!resposta.ok) {
        throw new Error(dados.erro || ("Erro HTTP " + resposta.status));
    }
    return dados;
}

async function apiEnviar(caminho, metodo, corpo) {
    const resposta = await fetch(API_BASE + caminho, {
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
        itens.forEach(function (h) {
            const b = document.createElement("button");
            b.type = "button";
            b.textContent = h.versiculo.referencia + " — continuar";
            b.addEventListener("click", function () {
                abrirVersiculo(h.versiculo.versiculo_id);
            });
            el.appendChild(b);
        });
    } catch (erro) {
        el.textContent = "Histórico indisponível (API offline?).";
    }
}

/* ---------------- LIVROS / CAPITULOS / VERSICULOS ---------------- */

async function carregarLivros() {
    const selectLivros = document.getElementById("book-select");
    if (!selectLivros) return;
    try {
        const livros = await apiGet("/livros");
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
        const vazio = document.getElementById("books-empty");
        if (vazio) vazio.textContent = "Escolha um livro para começar. Dados vindos do banco.";
    } catch (erro) {
        console.error("Erro:", erro);
        selectLivros.innerHTML = '<option value="">API offline — inicie o backend</option>';
    }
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
        CAPITULOS_CACHE = capitulos;
        grade.innerHTML = "";
        capitulos.forEach(function (cap) {
            const b = document.createElement("button");
            b.type = "button";
            b.textContent = cap.numero;
            b.setAttribute("aria-label", "Capítulo " + cap.numero);
            b.addEventListener("click", function () {
                carregarVersiculos(cap.id, cap.numero);
            });
            grade.appendChild(b);
        });
        const vazio = document.getElementById("books-empty");
        if (vazio) vazio.style.display = "none";
    } catch (erro) {
        grade.innerHTML = "<p>Não foi possível carregar os capítulos (" + erro.message + ").</p>";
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
            b.addEventListener("click", function () {
                abrirVersiculo(v.id);
            });
            grade.appendChild(b);
        });
    } catch (erro) {
        grade.innerHTML = "<p>Não foi possível carregar os versículos (" + erro.message + ").</p>";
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
        const dados = await apiGet("/pesquisa/versiculos?q=" + encodeURIComponent(termo) + "&limite=50");
        let resultados = dados.resultados || [];
        if (filtroLivro) {
            resultados = resultados.filter(function (r) { return r.livro === filtroLivro; });
        }
        if (filtroCapitulo) {
            resultados = resultados.filter(function (r) { return String(r.capitulo) === String(filtroCapitulo); });
        }
        if (resumo) resumo.textContent = resultados.length + " resultado(s) para \"" + termo + "\".";
        lista.innerHTML = "";
        resultados.forEach(function (r) {
            const card = document.createElement("article");
            const h = document.createElement("h3");
            h.textContent = r.referencia;
            const p = document.createElement("p");
            p.textContent = r.texto;
            const bAbrir = document.createElement("button");
            bAbrir.type = "button";
            bAbrir.textContent = "Abrir";
            bAbrir.addEventListener("click", function () {
                mostrarConteudo("view-books");
                abrirVersiculo(r.versiculo_id);
            });
            const bFav = document.createElement("button");
            bFav.type = "button";
            bFav.textContent = "Favoritar";
            bFav.addEventListener("click", function () {
                favoritarVersiculo(r.versiculo_id);
            });
            card.appendChild(h);
            card.appendChild(p);
            card.appendChild(bAbrir);
            card.appendChild(bFav);
            lista.appendChild(card);
        });
        if (!resultados.length) lista.innerHTML = "<p>Nenhum resultado.</p>";
    } catch (erro) {
        if (resumo) resumo.textContent = "Pesquisa indisponível (" + erro.message + ").";
        lista.innerHTML = "";
    }
}

/* ---------------- TEMAS ---------------- */

async function carregarTemas() {
    const lista = document.getElementById("themes-list");
    const status = document.getElementById("themes-status");
    if (!lista) return;
    lista.innerHTML = "<p>Carregando temas...</p>";
    try {
        const temas = await apiGet("/temas");
        lista.innerHTML = "";
        if (status) status.textContent = temas.length + " tema(s) vindos do banco.";
        temas.forEach(function (t) {
            const card = document.createElement("article");
            const h = document.createElement("h3");
            h.textContent = t.nome;
            const p = document.createElement("p");
            p.textContent = t.total_versiculos + " versículo(s) vinculado(s).";
            const b = document.createElement("button");
            b.type = "button";
            b.textContent = "Ver versículos";
            b.addEventListener("click", function () {
                carregarVersiculosTema(t.id);
            });
            card.appendChild(h);
            card.appendChild(p);
            card.appendChild(b);
            lista.appendChild(card);
        });
    } catch (erro) {
        lista.innerHTML = "";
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
            const p = document.createElement("p");
            p.textContent = v.referencia + " — " + v.texto;
            const bFav = document.createElement("button");
            bFav.type = "button";
            bFav.textContent = "Favoritar " + v.referencia;
            bFav.addEventListener("click", function () {
                favoritarVersiculo(v.versiculo_id);
            });
            box.appendChild(p);
            box.appendChild(bFav);
        });
    } catch (erro) {
        box.innerHTML = "<p>Não foi possível carregar (" + erro.message + ").</p>";
    }
}

/* ---------------- PERSONAGENS ---------------- */

async function carregarPersonagens() {
    const lista = document.getElementById("people-list");
    const status = document.getElementById("people-status");
    if (!lista) return;
    lista.innerHTML = "<p>Carregando personagens...</p>";
    try {
        const pessoas = await apiGet("/personagens");
        lista.innerHTML = "";
        if (status) status.textContent = pessoas.length + " personagem(ns) vindos do banco.";
        pessoas.forEach(function (p) {
            const card = document.createElement("article");
            const h = document.createElement("h3");
            h.textContent = p.nome;
            const desc = document.createElement("p");
            desc.textContent = p.descricao || "Sem descrição.";
            const b = document.createElement("button");
            b.type = "button";
            b.textContent = "Ver detalhes";
            b.addEventListener("click", function () {
                carregarPersonagem(p.id);
            });
            card.appendChild(h);
            card.appendChild(desc);
            card.appendChild(b);
            lista.appendChild(card);
        });
    } catch (erro) {
        lista.innerHTML = "";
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
        box.innerHTML = "<p>Não foi possível carregar (" + erro.message + ").</p>";
    }
}

/* ---------------- FAVORITOS ---------------- */

async function favoritarVersiculo(versiculoId) {
    try {
        await apiEnviar("/favoritos", "POST", {
            usuario_id: USUARIO_ID,
            versiculo_id: versiculoId,
        });
        alert("Versículo favoritado!");
        carregarFavoritos();
    } catch (erro) {
        alert("Não foi possível favoritar: " + erro.message);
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
            const card = document.createElement("article");
            const h = document.createElement("h3");
            h.textContent = f.versiculo.referencia;
            const p = document.createElement("p");
            p.textContent = f.versiculo.texto;
            const bAbrir = document.createElement("button");
            bAbrir.type = "button";
            bAbrir.textContent = "Abrir";
            bAbrir.addEventListener("click", function () {
                mostrarConteudo("view-books");
                abrirVersiculo(f.versiculo.versiculo_id);
            });
            const bDel = document.createElement("button");
            bDel.type = "button";
            bDel.textContent = "Remover";
            bDel.addEventListener("click", async function () {
                try {
                    await apiEnviar("/favoritos/" + f.id, "DELETE");
                    carregarFavoritos();
                } catch (erro) {
                    alert("Erro ao remover: " + erro.message);
                }
            });
            card.appendChild(h);
            card.appendChild(p);
            card.appendChild(bAbrir);
            card.appendChild(bDel);
            lista.appendChild(card);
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
            const versiculoId = VERSICULO_ATUAL && !referencia
                ? VERSICULO_ATUAL.versiculo_id
                : await resolverVersiculoId(referencia || "Gênesis 1:1");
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
            const card = document.createElement("article");
            const h = document.createElement("h3");
            h.textContent = a.versiculo.referencia;
            const p = document.createElement("p");
            p.textContent = a.texto;
            const bEdit = document.createElement("button");
            bEdit.type = "button";
            bEdit.textContent = "Editar";
            bEdit.addEventListener("click", function () {
                EDICAO_ANOTACAO_ID = a.id;
                document.getElementById("note-reference").value = a.versiculo.referencia;
                document.getElementById("note-content").value = a.texto;
                document.getElementById("note-status").textContent = "Editando anotação #" + a.id;
            });
            const bDel = document.createElement("button");
            bDel.type = "button";
            bDel.textContent = "Excluir";
            bDel.addEventListener("click", async function () {
                try {
                    await apiEnviar("/anotacoes/" + a.id, "DELETE");
                    carregarAnotacoes();
                } catch (erro) {
                    alert("Erro ao excluir: " + erro.message);
                }
            });
            card.appendChild(h);
            card.appendChild(p);
            card.appendChild(bEdit);
            card.appendChild(bDel);
            lista.appendChild(card);
        });
    } catch (erro) {
        lista.innerHTML = "<p>Anotações indisponíveis (" + erro.message + ").</p>";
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
            const card = document.createElement("article");
            const ref = document.createElement("h3");
            ref.textContent = h.versiculo.referencia;
            const txt = document.createElement("p");
            txt.textContent = h.versiculo.texto;
            const data = document.createElement("p");
            data.textContent = h.data_acesso;
            const bAbrir = document.createElement("button");
            bAbrir.type = "button";
            bAbrir.textContent = "Abrir novamente";
            bAbrir.addEventListener("click", function () {
                mostrarConteudo("view-books");
                abrirVersiculo(h.versiculo.versiculo_id);
            });
            card.appendChild(ref);
            card.appendChild(txt);
            card.appendChild(data);
            card.appendChild(bAbrir);
            lista.appendChild(card);
        });
    } catch (erro) {
        lista.innerHTML = "";
        if (status) status.textContent = "Histórico indisponível (" + erro.message + ").";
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
                }
            } catch (erro) {
                console.error(erro);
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
    if (favReload) favReload.addEventListener("click", carregarFavoritos);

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

    // Carga inicial: home + livros (2 integrações imediatas).
    carregarInicio();
    carregarLivros();
});
