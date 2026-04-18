<div align="center">

# 🐦 X-Batch Media Downloader

**O canivete suíço definitivo para backup e extração em massa de mídias do X (Twitter).**

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg?style=flat-square&logo=python)](#)
[![OS: Windows](https://img.shields.io/badge/os-windows-success.svg?style=flat-square&logo=windows)](#)
[![Dependencies](https://img.shields.io/badge/dependencies-up%20to%20date-brightgreen.svg?style=flat-square)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg?style=flat-square)](#)

*Línguas: [🇺🇸 English](README.md) \| 🇧🇷 Português*

[Sobre](#-sobre) •
[Funcionalidades](#-funcionalidades) •
[Instalação](#-instalação) •
[Guia de Cookies](#-guia-dos-cookies-importante)

*Uma interface premium construída em Python (CustomTkinter) com o poder do `gallery-dl` e `yt-dlp` nos bastidores.*

</div>

---

> ### 📦 Só quer usar? Não precisa instalar nada.
> Baixe o `.exe` pronto na aba **[Releases](../../releases/latest)** → `X-Batch-Media-Downloader.exe` (~31 MB).<br>
> Abra, cole a URL do perfil, e manda bala. Zero dependências, zero Python, zero terminal.

---

## 💡 Sobre

Você pesquisa, faz curadoria ou precisa arquivar muito conteúdo do X de forma local?

Copiar e colar links um por um em sites lotados de anúncios já não dá mais. O **X-Batch Media Downloader** surgiu para matar esse problema: uma interface nativa, limpa (dark mode permanente) e extremamente rápida. Você insere o perfil, ele lista todas as mídias, você filtra o que quer, adiciona tags para se organizar, e baixa tudo em paralelo.

<br>

## ⚡ Funcionalidades

Deixamos as complexidades dos scripts de linha de comando pra trás. Olha o que você tem na mão:

| Recurso | Detalhe |
| :--- | :--- |
| **🚀 Downloads em Lote** | Engine multi-threading integrado. Baixe 10 vídeos ao mesmo tempo sem travar a interface. |
| **🎯 Filtros Cirúrgicos** | Achou um perfil com 5 mil mídias? Filtre apenas vídeos que tenham **> 50k views** ou **> 1 minuto** de duração. |
| **⭐ Multi-Favoritos** | Salve perfis e realize varreduras em todos os seus favoritos ao mesmo tempo com 1 clique. |
| **🏷️ Biblioteca Local** | Esqueça pastas desorganizadas. O app mantém um histórico persistente com sistema de Tags personalizadas. |
| **▶️ Player Embutido** | Sem precisar abrir o arquivo, assista aos vídeos baixados direto no app (via VLC). |

<details>
<summary><b>👀 Veja o resto da lista de recursos técnicos (Clique para expandir)</b></summary>

- Extração e renomeação inteligente (os arquivos pegam o contexto do tweet original)
- Dashboard com estatísticas de uso (quem você mais consome, total de gigabytes, etc)
- Agendamento para verificação e scrap em background
- Exportação de grids e tabelas para `.csv` ou `.txt`
- Desacoplado: Sistema de Plugins pronto, e até uma própria **API Local (Flask)** rodando na porta `5199` para você plugar seus bots externos.
</details>

<br>

## 🛠 Instalação

Como toda boa aplicação Python local, o setup é super rápido. <br>
*(Certifique-se de que o Python 3.10+ está no seu Path do Windows).*

**1. Clone e entre na pasta**
```bash
git clone https://github.com/SEU_USER/X-Batch-Media-Downloader.git
cd X-Batch-Media-Downloader
```

**2. Instale as dependências**
```bash
# Recomendado rodar dentro de uma venv, mas fique à vontade
pip install -r requirements.txt
```

**3. Tá pronto! Só rodar:**
```bash
python main.py
```
> **Nota do Player VLC:** Se quiser que o mini-player integrado funcione redondo, instale o [VLC Media Player normal do Windows](https://www.videolan.org/). Se não tiver ele instalado, o app é inteligente e usa o player nativo padrão do seu PC como "fallback". 

<br>

---

<div align="center">
  <h2>🍪 Guia dos Cookies (IMPORTANTE!)</h2>
  <img src="https://img.shields.io/badge/-Leitura_Obrigat%C3%B3ria-red?style=for-the-badge" height="25">
</div>

Hoje o X bloqueia bots e ferramentas que tentam listar perfis sem estarem "logados". Se você não colocar a chave de autenticação (os famosos *cookies de sessão*), a ferramenta não vai achar nada além de erros.

**Fique tranquilo, o app NÃO rouba sua senha. É apenas uma exportação de visão de navegação e dura enqunato você não deslogar no browser.**

### Como pegar e usar em 3 passos:

1. **Baixe a extensão exportadora:**
   No seu navegador (Chrome/Edge/Brave), pesquise na loja oficial e instale a extensão **[Get cookies.txt LOCALLY](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/ccpabecjkckheajnbhlgmmjdkcdgbnbn)**.
   
2. **Exporte do site oficial:**
   Abra uma nova aba, acesse **[X.com](https://x.com)** e faça seu login normal. Com a sua timeline aparecendo, clique no botão dessa extensão lá em cima (um biscoitinho) e depois em **Export** (ou Download). Ele vai baixar um arquivo de texto tipo `x.com_cookies.txt`.

3. **Pluge no App!** 🔥
   - Abra o **X-Batch Media Downloader**.
   - No topo direito da tela, procure o botão redondo com o emoji de **🍪**.
   - Clique e selecione aquele arquivo de texto salvo.
   - Vai ficar um aviso verde maravilhoso lá em cima dizendo `✅ x.com_cookies.txt`.
   
*(Acabou. Agora a API tem os mesmos superpoderes de leitura pública que a sua conta do Twitter tem).*

---

## 🤝 Quer Contribuir?

O projeto base roda usando [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) e o ecossistema brutal do `yt-dlp` e `gallery-dl`. 
Qualquer _Pull Request_ adicionando novos plugins de redes, arrumando views ou metadados da exportação é extremamente bem vindo.

1. Faça o Fork
2. Crie uma Branch para a feature (`git checkout -b feature/minha-feature`)
3. Commit! (`git commit -m 'feat: adicionei suporte a plataforma tal'`)
4. Push (`git push origin feature/minha-feature`)
5. Abra um PR!

---
<div align="center">
  <i>Construído com automação e insônia ❤️ </i>
</div>
