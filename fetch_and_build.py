#!/usr/bin/env python3
"""
O Observador Diário — Coletor e Gerador de Edição Diária (07h00 BRT)
Coleta notícias reais de feeds RSS públicos (Agência Brasil, G1, BBC, Reuters/Google News)
e opcionalmente estrutura as 7 perguntas jornalísticas usando a API Gemini.
Gera o arquivo `edicao_atual.json`, compatível diretamente com o botão
"Edição 07h -> Importar JSON" do aplicativo web.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from urllib.request import urlopen, Request

BRT = timezone(timedelta(hours=-3))

# Feeds públicos RSS confiáveis (substitua ou adicione novos conforme desejar)
FEEDS = [
    {"category": "Brasil", "subtag": "Agência Brasil", "url": "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml", "max": 2},
    {"category": "Economia", "subtag": "G1 Economia", "url": "https://g1.globo.com/rss/g1/economia/", "max": 2},
    {"category": "Minas Gerais", "subtag": "G1 Minas", "url": "https://g1.globo.com/rss/g1/minas-gerais/", "max": 2},
    {"category": "Ciência & Tech", "subtag": "G1 Ciência e Saúde", "url": "https://g1.globo.com/rss/g1/ciencia-e-saude/", "max": 1},
    {"category": "Internacional", "subtag": "BBC Brasil", "url": "https://feeds.bbci.co.uk/portuguese/rss.xml", "max": 2},
]


def fetch_rss_items(feed):
    items = []
    try:
        req = Request(feed["url"], headers={"User-Agent": "ObservadorDiario/1.0"})
        with urlopen(req, timeout=15) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item")[: feed["max"]]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            desc = (item.findtext("description") or "").strip()
            # Remove tags HTML simples do resumo
            import re
            desc_clean = re.sub(r"<[^>]+>", "", desc).strip()
            if title and link:
                items.append({
                    "category": feed["category"],
                    "subtag": feed["subtag"],
                    "title": title,
                    "summary": desc_clean[:400],
                    "link": link,
                })
    except Exception as exc:
        print(f"[AVISO] Falha ao ler {feed['url']}: {exc}", file=sys.stderr)
    return items


def structure_with_gemini(raw_item, api_key, today_iso):
    """Estrutura uma notícia real nas 7 perguntas usando a API Gemini, sem inventar fatos."""
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    prompt = f"""Você é editor-chefe do jornal digital 'O Observador Diário'.
Com base EXCLUSIVAMENTE nas informações abaixo, responda em JSON válido (sem markdown).
NÃO invente datas, números, declarações ou fatos que não estejam no texto. Quando algo não estiver confirmado no texto, diga explicitamente.

Título: {raw_item['title']}
Resumo: {raw_item['summary']}
Fonte: {raw_item['subtag']} ({raw_item['link']})
Categoria: {raw_item['category']}

Retorne um objeto JSON com exatamente estas chaves:
{{
  "oQue": "...",
  "quem": "...",
  "ondeQuando": "...",
  "contexto": "...",
  "importancia": "...",
  "consequencias": "...",
  "naoConfirmado": "...",
  "claims": [
    {{"type": "fato", "text": "..."}},
    {{"type": "apuracao", "text": "..."}}
  ]
}}"""
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }).encode("utf-8")
    req = Request(endpoint, data=payload, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(text)


def build_edition():
    now_brt = datetime.now(BRT)
    today_iso = now_brt.strftime("%Y-%m-%d")
    today_label = now_brt.strftime("%d/%m/%Y • Boletim 07h")
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()

    articles = []
    idx = 0
    for feed in FEEDS:
        for raw in fetch_rss_items(feed):
            idx += 1
            structured = None
            if api_key:
                try:
                    structured = structure_with_gemini(raw, api_key, today_iso)
                except Exception as exc:
                    print(f"[AVISO] Gemini indisponível para '{raw['title']}': {exc}", file=sys.stderr)

            answers = structured if structured else {
                "oQue": raw["summary"] or raw["title"],
                "quem": "Consulte a matéria original para lista completa de envolvidos.",
                "ondeQuando": today_label,
                "contexto": "Resumo coletado automaticamente do feed RSS oficial.",
                "importancia": "Selecionada na curadoria diária pela categoria " + raw["category"] + ".",
                "consequencias": "Aguardando apuração complementar ou leitura da fonte original.",
                "naoConfirmado": "Configure GEMINI_API_KEY para gerar análise automática detalhada em 7 pontos sem inventar dados.",
            }
            claims = (structured or {}).get("claims") or [
                {"type": "apuracao", "text": "Item coletado automaticamente do feed RSS; verifique a matéria original para confirmação integral."}
            ]

            articles.append({
                "id": f"ed-{today_iso}-{idx}",
                "featured": idx == 1,
                "category": raw["category"],
                "subtag": raw["subtag"],
                "title": raw["title"],
                "summary": raw["summary"],
                "date": today_iso,
                "dateLabel": today_label,
                "readTime": "3 min",
                "answers": {
                    "oQue": answers.get("oQue", ""),
                    "quem": answers.get("quem", ""),
                    "ondeQuando": answers.get("ondeQuando", ""),
                    "contexto": answers.get("contexto", ""),
                    "importancia": answers.get("importancia", ""),
                    "consequencias": answers.get("consequencias", ""),
                    "naoConfirmado": answers.get("naoConfirmado", ""),
                },
                "claims": claims,
                "sources": [
                    {"name": f"{raw['subtag']} — Matéria original", "url": raw["link"], "type": "Feed oficial"}
                ],
            })

    out_path = "edicao_atual.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)
    print(f"OK: {len(articles)} notícias gravadas em {out_path} ({today_label}).")


if __name__ == "__main__":
    build_edition()
