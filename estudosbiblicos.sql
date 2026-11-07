-- phpMyAdmin SQL Dump
-- version 5.2.3
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1:3307
-- Tempo de geração: 03/11/2026 às 22:19
-- Versão do servidor: 11.4.9-MariaDB
-- Versão do PHP: 8.3.28

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Banco de dados: `estudosbiblicos`
--

-- --------------------------------------------------------

--
-- Estrutura para tabela `anotacoes`
--

DROP TABLE IF EXISTS `anotacoes`;
CREATE TABLE IF NOT EXISTS `anotacoes` (
  `ID` int(11) NOT NULL AUTO_INCREMENT,
  `Texto` longtext NOT NULL,
  `CriadoEm` datetime NOT NULL DEFAULT current_timestamp(),
  `UsuarioID` int(11) NOT NULL,
  `VersiculoID` int(11) NOT NULL,
  PRIMARY KEY (`ID`),
  KEY `FK_Anotacoes_Usuario` (`UsuarioID`),
  KEY `FK_Anotacoes_Versiculo` (`VersiculoID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `capitulo`
--

DROP TABLE IF EXISTS `capitulo`;
CREATE TABLE IF NOT EXISTS `capitulo` (
  `ID` int(11) NOT NULL AUTO_INCREMENT,
  `Numero` int(11) NOT NULL,
  `LivroID` int(11) NOT NULL,
  PRIMARY KEY (`ID`),
  UNIQUE KEY `UQ_Capitulo_Livro_Numero` (`LivroID`,`Numero`)
) ;

-- --------------------------------------------------------

--
-- Estrutura para tabela `favoritos`
--

DROP TABLE IF EXISTS `favoritos`;
CREATE TABLE IF NOT EXISTS `favoritos` (
  `ID` int(11) NOT NULL AUTO_INCREMENT,
  `CriadoEm` datetime NOT NULL DEFAULT current_timestamp(),
  `UsuarioID` int(11) NOT NULL,
  `VersiculoID` int(11) NOT NULL,
  PRIMARY KEY (`ID`),
  UNIQUE KEY `UsuarioID` (`UsuarioID`,`VersiculoID`),
  KEY `FK_Favoritos_Versiculo` (`VersiculoID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `livro`
--

DROP TABLE IF EXISTS `livro`;
CREATE TABLE IF NOT EXISTS `livro` (
  `ID` int(11) NOT NULL AUTO_INCREMENT,
  `Nome` varchar(100) NOT NULL,
  `Testamento` varchar(50) NOT NULL,
  `Ordem` int(11) NOT NULL,
  PRIMARY KEY (`ID`),
  UNIQUE KEY `Ordem` (`Ordem`),
  UNIQUE KEY `Nome` (`Nome`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `tema`
--

DROP TABLE IF EXISTS `tema`;
CREATE TABLE IF NOT EXISTS `tema` (
  `ID` int(11) NOT NULL AUTO_INCREMENT,
  `Nome` varchar(100) NOT NULL,
  PRIMARY KEY (`ID`),
  UNIQUE KEY `Nome` (`Nome`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- --------------------------------------------------------

--
-- Estrutura para tabela `usuario`
--

DROP TABLE IF EXISTS `usuario`;
CREATE TABLE IF NOT EXISTS `usuario` (
  `ID` int(11) NOT NULL AUTO_INCREMENT,
  `Nome` varchar(100) NOT NULL,
  `SenhaHash` varchar(255) NOT NULL,
  PRIMARY KEY (`ID`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Despejando dados para a tabela `usuario`
--

INSERT INTO `usuario` (`ID`, `Nome`, `SenhaHash`) VALUES
(1, 'João', 'hash_teste_123'),
(2, 'João', 'hash_teste_123'),
(3, 'João', 'hash_teste_123');

-- --------------------------------------------------------

--
-- Estrutura para tabela `versiculo`
--

DROP TABLE IF EXISTS `versiculo`;
CREATE TABLE IF NOT EXISTS `versiculo` (
  `ID` int(11) NOT NULL AUTO_INCREMENT,
  `Numero` int(11) NOT NULL,
  `Texto` longtext NOT NULL,
  `CapituloID` int(11) NOT NULL,
  PRIMARY KEY (`ID`),
  UNIQUE KEY `UQ_Versiculo_Capitulo_Numero` (`CapituloID`,`Numero`)
) ;

-- --------------------------------------------------------

--
-- Estrutura para tabela `versiculotema`
--

DROP TABLE IF EXISTS `versiculotema`;
CREATE TABLE IF NOT EXISTS `versiculotema` (
  `VersiculoID` int(11) NOT NULL,
  `TemaID` int(11) NOT NULL,
  PRIMARY KEY (`VersiculoID`,`TemaID`),
  KEY `FK_VersiculoTema_Tema` (`TemaID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Restrições para tabelas despejadas
--

--
-- Restrições para tabelas `anotacoes`
--
ALTER TABLE `anotacoes`
  ADD CONSTRAINT `FK_Anotacoes_Usuario` FOREIGN KEY (`UsuarioID`) REFERENCES `usuario` (`ID`),
  ADD CONSTRAINT `FK_Anotacoes_Versiculo` FOREIGN KEY (`VersiculoID`) REFERENCES `versiculo` (`ID`);

--
-- Restrições para tabelas `capitulo`
--
ALTER TABLE `capitulo`
  ADD CONSTRAINT `FK_Capitulo_Livro` FOREIGN KEY (`LivroID`) REFERENCES `livro` (`ID`);

--
-- Restrições para tabelas `favoritos`
--
ALTER TABLE `favoritos`
  ADD CONSTRAINT `FK_Favoritos_Usuario` FOREIGN KEY (`UsuarioID`) REFERENCES `usuario` (`ID`),
  ADD CONSTRAINT `FK_Favoritos_Versiculo` FOREIGN KEY (`VersiculoID`) REFERENCES `versiculo` (`ID`);

--
-- Restrições para tabelas `versiculo`
--
ALTER TABLE `versiculo`
  ADD CONSTRAINT `FK_Versiculo_Capitulo` FOREIGN KEY (`CapituloID`) REFERENCES `capitulo` (`ID`);

--
-- Restrições para tabelas `versiculotema`
--
ALTER TABLE `versiculotema`
  ADD CONSTRAINT `FK_VersiculoTema_Tema` FOREIGN KEY (`TemaID`) REFERENCES `tema` (`ID`),
  ADD CONSTRAINT `FK_VersiculoTema_Versiculo` FOREIGN KEY (`VersiculoID`) REFERENCES `versiculo` (`ID`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
