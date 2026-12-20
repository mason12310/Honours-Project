# Singular Comunicados

Skill Claude Code pra gerar **qualquer mensagem/comunicado/manual** da Singular Contabilidade em PDF padronizado (paleta preto/verde, A4 portrait, sistema de blocos modulares).

## Pra que serve

Gera PDFs como:
- Comunicados oficiais de mudanças legislativas (Lucro Presumido, NFS-e, ISS, ICMS…)
- Manuais e guias (boas práticas, onboarding cliente…)
- Avisos urgentes (prazos, fechamento de obrigações…)
- Comparativos antes/depois (impacto tributário, simulações…)

Tudo no mesmo padrão visual — equipe não precisa pensar em layout.

## Instalação como skill Claude Code

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/ustoppble/singular-comunicados ~/.claude/skills/singular-comunicados
cd ~/.claude/skills/singular-comunicados
./install.sh
```

No Claude Code:

> *"gera comunicado sobre [tema] baseado em [fonte]"*

Claude lê SKILL.md, estrutura o conteúdo em blocos, salva YAML, gera PDF.

## Uso manual (CLI)

```bash
cd ~/.claude/skills/singular-comunicados

# Copia exemplo mais próximo do seu caso
cp exemplos/lucro-presumido.yaml documentos/meu-comunicado.yaml

# Edita YAML — ajusta cover + páginas + blocos
nano documentos/meu-comunicado.yaml

# Gera PDF
python3 scripts/gerar.py documentos/meu-comunicado.yaml
```

PDF sai em `documentos/[filename].pdf`.

## Estrutura

```
singular-comunicados/
├── SKILL.md                   # Instruções pro Claude (blocos, regras, workflow)
├── README.md
├── install.sh
├── requirements.txt
├── LICENSE
├── template/
│   ├── comunicado.html.j2     # Template Jinja2 (sistema de blocos)
│   └── logo.svg               # Logo SINGULAR
├── scripts/
│   └── gerar.py               # YAML → HTML → PDF
├── exemplos/
│   ├── lucro-presumido.yaml   # Comunicado mudança tributária
│   ├── nfse-simples.yaml      # Aviso obrigatoriedade fiscal
│   └── boas-praticas.yaml     # Manual com practice-cards
└── documentos/                # Outputs (gitignored)
```

## Blocos disponíveis

Ver `SKILL.md` pra docs completas. Resumo:

| Bloco | Uso |
|---|---|
| `lead` | Parágrafo grande de abertura |
| `paragraph` | Texto corrido (com `style` opcional) |
| `kicker` + `h2` | Subtítulos no meio da página |
| `stat-cards` | 2 cards pretos com números/datas |
| `points-list` | Lista branca com setas verdes |
| `alert` | Card branco com border verde |
| `compare` | 2 cards lado-a-lado (antes/depois) |
| `practice-cards` | Grid 2x2 numerado |
| `closing` | Banda preta final com WhatsApp CTA |

## Design system

- Cores: `#0a0a0a` (preto), `#3DE072` (verde Singular), `#f5f5f5` (surface), branco
- Fonte: Helvetica Neue, letter-spacing -0.16px
- Layout: A4 portrait, capa preta + páginas surface
- CTA WhatsApp `(54) 99100-0520` automático em todo closing

**Sem emojis no PDF.** Sem ouro/amarelo. Sem gradientes.

## Privacidade

Repo público = só template + exemplos com texto público.

Comunicados com dados sensíveis de cliente: faça fork privado ou mantenha localmente (`documentos/` é gitignored).

## Troubleshooting

**`block.items` error:** colisão com método dict do Python. Template já usa `block["items"]` — não edite.

**Chrome não encontrado:** instale Google Chrome ou Chromium.

**PDF estourou páginas:** texto longo demais. Encurte ou divida em mais uma página.

## Contato

Singular Contabilidade · (54) 99100-0520 · contato@singularcontabilidade.com.br

## Licença

MIT
