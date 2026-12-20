---
name: singular-comunicados
description: Gera comunicados, avisos e manuais PDF padronizados da Singular Contabilidade. Layout flexível com sistema de blocos modulares (cover + páginas com lead, parágrafos, stat-cards, points-list, alert, compare, practice-cards, closing). Paleta preto/verde Singular, A4 portrait. Trigger on "comunicado singular", "novo aviso", "manual contábil", "gerar PDF singular", "documento singular".
---

# Singular Comunicados

Skill pra criar **qualquer tipo de comunicado/aviso/manual** da Singular Contabilidade em PDF padronizado.

## Quando usar

- "gera comunicado sobre [tema]"
- "novo aviso pra clientes sobre [X]"
- "manual de [Y] pra Singular"
- "documento PDF singular sobre [Z]"
- "atualização legislativa em PDF"

## Pipeline

1. **Coletar** texto fonte (DOCX, link, mensagem, briefing)
2. **Estruturar** em páginas + blocos (ver "Blocos disponíveis")
3. **Criar** YAML em `documentos/slug-do-comunicado.yaml`
4. **Rodar** `python3 scripts/gerar.py documentos/slug.yaml`
5. **Mostrar** PDF em `documentos/slug.pdf`

## Estrutura YAML

```yaml
title: "Nome do Comunicado"
filename: "slug-arquivo"          # nome do PDF gerado

# Capa
cover_brand: "Comunicado oficial · Importante"
cover_h1: 'Título com <span class="accent">palavra verde</span>'
cover_sub: "Subtítulo do comunicado"
cover_footer_right: "Edição 2026"

# Footer das páginas internas
footer_right: "Nome curto"

# Páginas (cada uma vira slide A4)
pages:
  - kicker: "Texto verde acima do título"
    section: "Título da página"
    blocks:
      - { type: lead, html: "Parágrafo destaque inicial" }
      - { type: paragraph, html: "Texto corrido" }
      # ... outros blocos
```

## Blocos disponíveis

### `lead` — Parágrafo grande de abertura
```yaml
- { type: lead, html: "Texto introdutório com <strong>destaque</strong>" }
```

### `paragraph` — Parágrafo padrão
```yaml
- { type: paragraph, html: "Texto corrido com <strong>negrito</strong>" }
- { type: paragraph, style: "margin-top: 4mm; color: rgba(0,0,0,0.7);", html: "..." }
```

### `kicker` + `h2` — Subtítulos no meio da página
```yaml
- { type: kicker, text: "Importante" }
- { type: h2, text: "Pontos de atenção", style: "margin-bottom: 4mm;" }
```

### `stat-cards` — 2 cards pretos com números/valores
```yaml
- type: stat-cards
  items:
    - { k: "Label", v: "R$ 1.250.000", desc: "Descrição opcional" }
    - { k: "Outro", v: "01/09/2026", desc: "..." }
```

### `points-list` — Lista branca com setas verdes
```yaml
- type: points-list
  items:
    - "Primeiro item com <strong>destaque</strong>"
    - "Segundo item"
    - "Terceiro item"
```

### `alert` — Card branco com border verde à esquerda
```yaml
- type: alert
  label: "Importante"           # opcional
  paragraphs:
    - "Primeiro parágrafo do alerta"
    - "Segundo parágrafo opcional"
```

### `compare` — 2 cards lado-a-lado (antes/depois)
```yaml
- type: compare
  before:
    when: "Antes da mudança"
    label: "IRPJ apurado"
    value: "R$ 34.000,00"
    delta: "Base atual"
  after:
    when: "Após a mudança"
    label: "IRPJ apurado"
    value: "R$ 35.500,00"
    delta: "Variação: + R$ 1.500,00 · 4,41%"
```

### `practice-cards` — Grid 2x2 de cards numerados (boas práticas)
```yaml
- type: practice-cards
  items:
    - { num: "1", title: "Título da prática", desc: "Descrição curta" }
    - { num: "2", title: "Outra prática", desc: "..." }
    - { num: "3", title: "...", desc: "..." }
    - { num: "4", title: "...", desc: "..." }
```

### `closing` — Banda preta de fechamento com CTA WhatsApp
```yaml
- type: closing
  paragraphs:
    - 'Texto principal com <strong style="color:#fff;">destaque branco</strong>'
    - "Segundo parágrafo opcional"
  signature: 'Atenciosamente,<br><strong>Equipe Singular</strong>'  # opcional, default já vem
```

**Closing sempre vem com botão WhatsApp `(54) 99100-0520` automaticamente.**

## Regras críticas

### ❌ NUNCA faça
- **NÃO** invente dados não presentes no texto fonte. Fidelidade > criatividade.
- **NÃO** use emojis no PDF (sem 🚨📌⚠️ etc.) — design system Singular não permite.
- **NÃO** use ouro/amarelo — paleta é só preto + verde + branco/cinza.
- **NÃO** assine como pessoa específica em comunicado oficial (use "Equipe Singular").
- **NÃO** adicione CTAs ou frases promocionais não presentes no original.

### ✅ SEMPRE faça
- Confirme fonte do conteúdo antes (DOCX? Link oficial? Briefing?)
- Mantenha valores monetários no formato R$ X.XXX,XX (vírgula decimal)
- Datas no formato DD/MM/AAAA
- Use `<strong>` pra destaques (não emoji)
- WhatsApp vem automático no closing — sempre presente

## Workflow exemplo

Usuário: "gera comunicado sobre nova alíquota ISS 2026"

Claude:
1. Pergunta fonte (link da resolução? texto? DOCX?)
2. Pergunta título/subtítulo desejados
3. Estrutura em 2-3 páginas com blocos apropriados:
   - Pág 2: lead + stat-cards (alíquota antiga vs nova) + points-list (regras)
   - Pág 3: alert (recomendação) + closing
4. Salva `documentos/iss-2026.yaml`
5. Roda `python3 scripts/gerar.py documentos/iss-2026.yaml`
6. Mostra PDF

## Tipos típicos de comunicado por blocos sugeridos

**Atualização legislativa:** lead → paragraphs → stat-cards → points-list → alert → closing

**Manual/guia:** lead → paragraphs → practice-cards → closing

**Comparativo antes/depois:** lead → paragraph → compare → paragraph → closing

**Aviso simples:** lead → paragraph → alert → closing

## Arquivos relacionados

- `template/comunicado.html.j2` — template Jinja2 (NÃO editar sem aprovar)
- `template/logo.svg` — logo SINGULAR
- `scripts/gerar.py` — renderizador YAML → HTML → PDF
- `exemplos/` — 3 modelos prontos (lucro-presumido, nfse-simples, boas-praticas)
- `documentos/` — onde ficam os comunicados gerados

## Setup (1x por máquina)

```bash
cd ~/.claude/skills/singular-comunicados
./install.sh
```
