# O Observador Diário — Backend de Atualização Diária (07h00 BRT)

Esta estrutura gratuita usa **GitHub Actions + Python (somente biblioteca padrão)** para atualizar o arquivo `edicao_atual.json` todos os dias às **07h00 (horário de Brasília)**.

## Arquivos incluídos
- `fetch_and_build.py`: lê feeds RSS oficiais (Agência Brasil, G1 Economia, G1 Minas, G1 Ciência e Saúde, BBC Brasil) e gera `edicao_atual.json` no formato exato do aplicativo web.
- `.github/workflows/daily_edition.yml`: agenda a execução automática diária às **10:00 UTC (07:00 BRT)**.

## Como ativar em 3 passos
1. Crie um repositório no GitHub e envie estes arquivos junto com `observador_diario.html` (renomeado para `index.html`).
2. *(Opcional, recomendado)* Em **Settings → Secrets and variables → Actions**, adicione o segredo `GEMINI_API_KEY` para que o script estruture automaticamente cada notícia nas **7 perguntas explicativas** e separe fatos de pontos em apuração.
3. Ative o **GitHub Pages** (branch `main`, pasta `/`). Para conectar o site automaticamente ao `edicao_atual.json`, basta usar `fetch('./edicao_atual.json')` na inicialização ou importar o JSON pelo botão **Edição 07h** do aplicativo.

## Teste manual no seu computador
```bash
python3 fetch_and_build.py
```
O arquivo `edicao_atual.json` será criado na mesma pasta e pode ser colado diretamente em **Edição 07h → Carregar edição** no aplicativo.
