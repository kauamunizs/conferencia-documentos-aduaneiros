#!/usr/bin/env python3
"""Gera a versão em arquivo único do dashboard (abre com dois cliques, sem rede).

O dashboard publicado busca por fetch a base do México, os lotes e os
follow-ups. Em arquivo local (file://) esse fetch falha, então aqui os JSONs
vão embutidos no próprio HTML e um fetch de mentira responde com eles. O
código do dashboard não muda: a versão offline é gerada a partir do mesmo
comex-dashboard.html a cada deploy.

Uso: python3 tools/build-offline.py [saida.html]
"""
import datetime
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL_PUBLICA = 'https://kauamunizs.github.io/conferencia-documentos-aduaneiros/'


def ler_json(caminho):
    with open(os.path.join(RAIZ, caminho), encoding='utf-8') as f:
        return json.load(f)


def coletar_dados():
    dados = {'mexico-seed.json': ler_json('mexico-seed.json')}
    for pasta in ('lotes', 'mexico-followup'):
        indice = ler_json(os.path.join(pasta, 'index.json'))
        dados[pasta + '/index.json'] = indice
        for item in indice:
            dados[pasta + '/' + item['arquivo']] = ler_json(os.path.join(pasta, item['arquivo']))
    return dados


def main():
    saida = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, 'comex-dashboard-offline.html')
    with open(os.path.join(RAIZ, 'comex-dashboard.html'), encoding='utf-8') as f:
        html = f.read()

    dados = coletar_dados()
    # ensure_ascii evita qualquer caractere solto dentro do <script>; o "</"
    # escapado impede um texto de fechar a tag antes da hora.
    embutido = json.dumps(dados, ensure_ascii=True, separators=(',', ':')).replace('</', '<\\/')
    gerado = datetime.date.today()
    quando = gerado.strftime('%d/%m/%Y')

    shim = (
        '<script>\n'
        '/* Versao offline: gerada em ' + quando + '. Os lotes e a base do Mexico abaixo sao de\n'
        '   dentro deste arquivo; o fetch so cai na rede para o que nao estiver aqui\n'
        '   (por exemplo, a sincronizacao com o GitHub). */\n'
        '(function () {\n'
        '  window.__COMEX_OFFLINE__ = true;\n'
        '  var DADOS = ' + embutido + ';\n'
        '  var fetchReal = window.fetch ? window.fetch.bind(window) : null;\n'
        '  window.fetch = function (url, opts) {\n'
        '    var chave = String(url).split("?")[0];\n'
        '    if (Object.prototype.hasOwnProperty.call(DADOS, chave)) {\n'
        '      return Promise.resolve(new Response(JSON.stringify(DADOS[chave]), {\n'
        '        status: 200, headers: { "Content-Type": "application/json" }\n'
        '      }));\n'
        '    }\n'
        '    return fetchReal ? fetchReal(url, opts) : Promise.reject(new Error("sem rede"));\n'
        '  };\n'
        '  document.addEventListener("DOMContentLoaded", function () {\n'
        '    var etiqueta = document.createElement("div");\n'
        '    etiqueta.textContent = "Versao offline \\u00b7 gerada em ' + quando + '";\n'
        '    etiqueta.title = "Lotes e base do Mexico desta copia sao os de ' + quando + '. Para os mais novos, gere outra copia.";\n'
        '    etiqueta.style.cssText = "position:fixed;left:10px;bottom:10px;z-index:50;padding:4px 10px;' +
        'border-radius:999px;font:600 11.5px system-ui,sans-serif;background:#1b2330;color:#cfd8e6;' +
        'opacity:.85;pointer-events:none;";\n'
        '    document.body.appendChild(etiqueta);\n'
        '  });\n'
        '})();\n'
        '</script>\n'
    )

    if html.count('<head>') != 1:
        sys.exit('esperava exatamente um <head> no dashboard')
    html = html.replace('<head>', '<head>\n' + shim, 1)

    # O tutorial ilustrado (25 imagens) nao vai embutido: o link aponta para o
    # endereco publicado, que abre onde a rede deixar.
    html = html.replace('href="tutorial-ce/"', 'href="' + URL_PUBLICA + 'tutorial-ce/"')
    html = html.replace('<title>', '<title>[offline] ', 1)

    with open(saida, 'w', encoding='utf-8') as f:
        f.write(html)
    print('gerado: %s (%d KB, %d arquivos de dados embutidos)' % (saida, os.path.getsize(saida) // 1024, len(dados)))


if __name__ == '__main__':
    main()
