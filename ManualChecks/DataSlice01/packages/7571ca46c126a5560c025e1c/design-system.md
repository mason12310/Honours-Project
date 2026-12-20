# Singular Design System

Paleta, tipografia e componentes da Singular Contabilidade. Aplicado em propostas, manuais, materiais comerciais.

## Cores (tokens)

| Token | Hex | Uso |
|---|---|---|
| `black` | `#0a0a0a` | Background dark (capa, closing, invest-card), texto em surface clara |
| `green` | `#3DE072` | Accent vibrante (kickers, barras, CTAs, destaques) — verde Singular do site |
| `white` | `#FFFFFF` | Texto em dark, cards em surface |
| `surface` | `#f5f5f5` | Canvas das páginas de conteúdo (não branco puro) |
| `text-dark` | `rgba(0,0,0,0.87)` | Texto principal sobre surface |
| `text-muted` | `rgba(0,0,0,0.58)` | Texto secundário, metadata |
| `text-white-soft` | `rgba(255,255,255,0.85)` | Texto em surface dark |

**NUNCA usar:**
- Verde escuro tipo Starbucks `#006241` (paleta antiga, descartada)
- Ouro / amarelo
- Vermelhos / tons quentes

## Tipografia

**Família única:** `"Helvetica Neue", Helvetica, Arial, sans-serif`

**Letter-spacing global:** `-0.16px` (tight, premium)

**Escala:**

| Token | Tamanho | Peso | Uso |
|---|---|---|---|
| `h1-cover` | 56px | 600 | Capa H1 (com accent verde em palavra-chave) |
| `h2-section` | 32px | 600 | Título de seção (precedido por barra verde 8x32px) |
| `h3-sub` | 18px | 600 | Subtítulo dentro de seção |
| `kicker` | 12px | 700 | UPPERCASE, letter-spacing 3px, color green |
| `lead` | 19px | 400 | Parágrafo introdutório |
| `body` | 14px | 400 | Texto corrido |
| `small` | 11-12px | 400 | Metadata, labels |

## Componentes

### Capa
- Background `black` integral
- Logo SINGULAR branco com underline branca
- Kicker verde "PROPOSTA COMERCIAL · ANO"
- H1 multi-linha com 1 palavra-chave em `green`
- Bloco cliente destacado com divider acima
- Footer com label + validade

### Header bar (páginas de conteúdo)
- Logo + label "SINGULAR · PROPOSTA [CLIENTE]" à esquerda
- Page number à direita
- Border-bottom 2px solid black

### Card (genérico)
- `border-radius: 12px`
- `background: white`
- `box-shadow: 0 8px 12px rgba(0,0,0,0.04), 0 0 6px rgba(0,0,0,0.06)`

### Diagnostic card (pontos identificados)
- Border-left 6px green
- Label kicker
- Lista com bullet `→` verde

### Credibility cards (4 cards black)
- 4 colunas iguais
- Bg black, radius 12px
- Número grande verde + label branca

### Outcome card (4 cards 2x2)
- Bg white, radius 10px
- Border-top 4px green
- Número em círculo black com texto green
- Title + descrição curta

### Service list
- Bg white, radius 12px
- ✓ verde no incluso
- — cinza no excluso

### Invest-card (destaque do valor)
- Bg black, radius 14px
- Label "HONORÁRIO BASE" verde
- Valor R$ XXX em 48px branco + /mês cinza claro
- Scope descritivo abaixo
- 4 pills white (radius 8px) com extras

### Pills (extras dentro invest-card)
- Bg white, radius 8px
- Label kicker pequeno (10px, uppercase, muted)
- Valor 14px bold black

### Closing band
- Bg black, radius 16px
- H3 "Vamos começar?" com 1 palavra verde
- Subtitle parágrafo
- Divider line transparente
- Contact row 3 cols (WhatsApp / E-mail / Validade)
- Divider line transparente
- Signature à esquerda + CTA pill verde à direita
- **page-break-inside: avoid** obrigatório (não pode quebrar)

### CTA pill
- Bg green, radius 50px (full pill)
- Texto black (não branco — contraste melhor)
- Padding 12px 28px
- Hover: scale(0.95) ao clicar (mobile spirit)

## Layout

- **Formato:** A4 portrait (210mm x 297mm)
- **Margem:** 22mm laterais, 22mm topo, 25mm rodapé
- **@page margin:** 0 (controle total via .page)
- **page-break-after: always** entre seções
- **Espaçamentos vertical:** 5-8mm entre componentes

## Anti-padrões (não fazer)

❌ Sombras pesadas (Material elevation 4+)
❌ Gradientes (paleta é solid-color-block)
❌ Múltiplas fontes (só Helvetica Neue)
❌ Emojis no corpo (✓/→ são glifos, não emojis)
❌ Texto justificado (sempre `text-align: left`)
❌ Border-radius > 16px exceto pills (50px)
❌ Cor verde em texto longo (cansa o olho — só em destaques pontuais)
❌ Capa colorida diferente de preto (capa = sempre preto)

## Referência viva

PDFs aprovados como referência visual:
- `exemplos/_padrao-aprovado.pdf` (gerado de `_exemplo.yaml`)
