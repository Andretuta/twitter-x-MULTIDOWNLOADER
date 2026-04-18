# X-Batch Media Downloader 🐦📥

Bem-vindo ao **X-Batch Media Downloader**! Uma ferramenta de desktop poderosa e com interface premium projetada para **buscar, selecionar e baixar arquivos de mídia em lote** (vídeos, imagens e GIFs) de múltiplos perfis do X (antigo Twitter) ou de tweets individuais.

Perfeito para arquivistas, criadores de conteúdo e pesquisadores que precisam de uma forma robusta de coletar mídia em alta resolução com organização e histórico persistente.

---

## ✨ Funcionalidades Principais (Features)

1. **🚀 Busca em Múltiplos Perfis**: Faça a varredura da aba "Mídia" de qualquer perfil ou insira o link de um tweet individual.
2. **🎯 Busca Múltipla Rápida**: Busque todas as mídias de todos os seus "Perfis Favoritos" com um único clique.
3. **🔎 Filtro e Ordenação Avançados**: Filtre os resultados por texto, likes mínimos, views, duração e ordene por popularidade ou data.
4. **📥 Download em Lote (Batch)**: Baixe dezenas de vídeos simultaneamente com gerenciamento inteligente de threads via `yt-dlp`.
5. **🖼️ Suporte a Imagens**: Ative a opção para encontrar e baixar não apenas vídeos, mas também fotos da galeria.
6. **📜 Histórico Persistente**: Veja tudo o que já foi baixado, identifique os com sucesso/erro, busque no histórico e exporte para `.CSV`.
7. **🏷️ Sistema de Tags**: Adicione tags personalizadas (ex: *vlog*, *engraçado*, *referência*) aos seus downloads para organizar sua biblioteca.
8. **⭐ Favoritos**: Salve seus criadores favoritos para acesso instantâneo no menu superior.
9. **⏰ Agendamento Automático (Auto-verificação)**: Configure a ferramenta para buscar novas mídias do perfil automaticamente a cada X minutos.
10. **▶️ Player Embutido**: Assista aos vídeos salvos dentro do próprio app usando uma interface elegante (usa `python-vlc`).
11. **🌐 API REST Local**: Otimize suas automações ativando a API local (ex: dispare downloads remotamente via `localhost:5199`).
12. **📋 Renomeação Automática**: Renomeie os arquivos baseando-se no texto original do tweet para preservar o contexto da mídia.
13. **🔔 Notificações Nativas**: Receba "Toast Notifications" do Windows ao finalizar downloads longos.
14. **📊 Dashboard de Estatísticas**: Monitore quem você mais baixa e qual volume de dados já salvou.
15. **📤 Exportação de URLs**: Exporte os links resultantes da sua busca ou histórico para arquivos `.TXT` ou `.CSV`.
16. **🧩 Sistema de Plugins**: Arquitetura pronta para plugar novas redes sociais no futuro.

---

## 🛠️ Instalação Passo a Passo

### Pré-requisitos
- Sistema Operacional **Windows 10 ou 11**.
- **Python 3.10+** instalado (marque a opção _"Add Python to PATH"_ ao instalar).
- **VLC Media Player** instalado no sistema (necessário para o player de vídeo embutido funcionar).

### Passo 1: Clonar o Repositório
Baixe este repositório para o seu computador:
```bash
git clone https://github.com/SEU_USUARIO/X-Batch-Media-Downloader.git
cd X-Batch-Media-Downloader
```
*(Se preferir, extraia o arquivo ZIP do projeto em uma pasta).*

### Passo 2: Instalar Dependências
Abra o terminal (CMD/PowerShell) dentro da pasta do projeto e instale as bibliotecas necessárias:
```bash
pip install -r requirements.txt
```

### Passo 3: Executar a Aplicação
Após instalar tudo, basta iniciar o programa com:
```bash
python main.py
```

---

## 🍪 Guia Essencial: Como Exportar e Usar "Cookies"

O Twitter/X bloqueia ferramentas automáticas de visualizar perfis para quem não está logado. Por causa disso, o **X-Batch Media Downloader** precisa dos seus "cookies de sessão" para atuar como se fosse você navegando.

**Siga este tutorial de 1 minuto para baixar seus cookies com segurança:**

1. Abra o navegador base Chromium de sua preferência (Google Chrome, Edge, Brave, Opera, etc).
2. Acesse a loja de extensões e instale a **"Get cookies.txt LOCALLY"**:
   👉 [Link para o Chrome Web Store](https://chrome.google.com/webstore/detail/get-cookiestxt-locally/ccpabecjkckheajnbhlgmmjdkcdgbnbn)
3. Após instalar a extensão, **entre no site X.com e faça o seu login normal**.
4. Estando logado e visualizando sua timeline no X, clique no ícone da extensão "Get cookies.txt LOCALLY" lá no topo do seu navegador (ícone de um biscoito com uma seta).
5. Clique no botão **"Export"** ou **"Download"** (Formato Netscape).
6. Ele fará o download de um arquivo chamado `x.com_cookies.txt` (ou nome parecido).

### Ativando os Cookies no App
1. Abra o **X-Batch Media Downloader**.
2. Na barra superior direita, clique no botão redondo com ícone de Biscoito **(🍪)**.
3. Selecione o arquivo `.txt` que você acabou de baixar pelo navegador.
4. O aviso verde aparecerá na interface **✅ [Nome do Arquivo]**.
5. **Pronto!** Agora você pode buscar perfis inteiros ou links restritos normalmente. A ferramenta está autenticada.

---

## 💻 Manual Básico de Uso

- **Aba "🔍 Buscar":** Insira o link de um perfil (ex: `https://x.com/mkbhd`) e clique em Buscar. Assista os cards sendo carregados e use as opções à direita do topo para filtrar vídeos que têm menos de XYZ likes.
- **Botões do Card:** Embaixo das informações existe o botão ▶️ para assistir o que já foi baixado, e o botão 🏷️ para escolher as tags que classificam o download.
- **Aba "📜 Histórico":** Veja os downloads bem e mal-sucedidos. Botões à direita permitem buscar o vídeo de novo no twitter e adicionar tags sem estar baixando.
- **Aba "📊 Painel":** Lá você define e liga/desliga o motor de Auto-agendamento e gerencia os seus Favoritos, além de ver gráficos dos autores mais consumidos.
- **Botão "⬇ Baixar Selecionados":** Desce os arquivos e tenta usar até X conexões assíncronas em paralelo para maximizar velocidade (Ajuste o slider na ToolBar inferior para o número de downloads paralelos entre 1 e 10).

---

## ⚠️ Isenção de Responsabilidade (Disclaimer)
Esta ferramenta deve ser usada para fins **pessoais, arquivamento local e educação**. Por favor, respeite os termos de serviço das plataformas suportadas e os direitos autorais da mídia extraída. A ferramenta não burla contas fechadas às quais você já não tenha aprovação para seguir.

*Desenvolvido em Python Moderno com CustomTkinter. Motor baseado em `gallery-dl` e `yt-dlp`.*
