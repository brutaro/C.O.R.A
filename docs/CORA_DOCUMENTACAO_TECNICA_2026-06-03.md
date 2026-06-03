# C.O.R.A. - Documentacao tecnica das entregas de junho de 2026

Periodo de referencia: junho de 2026

Escopo deste documento: entregas realizadas em junho de 2026 ate 03/06/2026.

## 1. Visao geral

Em junho de 2026 foi iniciada a frente de analytics do C.O.R.A., com painel proprio no frontend e agregacao de dados a partir do Firebase/Firestore.

A implementacao foi feita do zero para o C.O.R.A., sem reaproveitar a camada de analytics da L.A.R.A., pois a L.A.R.A. usa Supabase e o C.O.R.A. usa Firebase como fonte de autenticacao, historico de conversas e base de analytics.

Objetivos tecnicos desta etapa:

- criar endpoint autenticado de analytics no backend;
- consolidar metricas globais de uso a partir do Firestore;
- garantir leitura de todos os usuarios, e nao apenas do usuario logado;
- preservar o filtro exclusivo do C.O.R.A. pelo namespace `notas_conflito_interesse`;
- criar tela visual de analytics com identidade do C.O.R.A.;
- adicionar icone de acesso ao analytics no frontend;
- corrigir rolagem da tela do painel;
- adicionar drill down nas barras de volume diario;
- registrar tempos operacionais das novas consultas para evolucao das metricas;
- validar build, testes e execucao local em Docker.

## 2. Fonte de dados do analytics

O analytics do C.O.R.A. usa Firebase Admin SDK no backend para leitura global do Firestore.

Estrutura consultada:

```text
users/{uid}
users/{uid}/conversations/{conversationId}
users/{uid}/conversations/{conversationId}/messages/{messageId}
```

O usuario logado serve para autenticar o acesso ao painel, mas a agregacao nao fica restrita ao historico desse usuario. O backend percorre os usuarios existentes no Firestore e consolida as conversas do C.O.R.A. de forma global.

Filtros obrigatorios aplicados:

```text
assistant_slug = "cora"
knowledge_namespace = "notas_conflito_interesse"
```

Esses filtros preservam a regra operacional do C.O.R.A. e evitam mistura com outros assistentes ou outros namespaces.

## 3. Endpoint de analytics

Foi criado o endpoint:

```http
GET /api/analytics
```

Arquivo principal:

```text
CORA/backend/main.py
```

Parametros aceitos:

- `period_days`: periodo de agregacao, com minimo `1` e maximo `90`; default atual: `14`;
- `timezone_name`: fuso horario de agregacao; default atual: `America/Sao_Paulo`.

Requisitos de seguranca:

- exige token Firebase valido via `verify_token`;
- sem token, retorna `401 Unauthorized`;
- opcionalmente pode restringir acesso por e-mail com `ANALYTICS_ALLOWED_EMAILS`;
- se `ANALYTICS_ALLOWED_EMAILS` nao estiver configurado, qualquer usuario autenticado consegue acessar o painel.

Cache:

- cache simples em memoria por chave `period_days:timezone_name`;
- TTL configuravel por `ANALYTICS_CACHE_TTL_SECONDS`;
- default atual: `60` segundos.

## 4. Agregacao de metricas

Foi criado modulo puro de calculo de metricas:

```text
CORA/backend/src/analytics/metrics.py
```

Funcao principal:

```python
compute_cora_analytics(users, conversations, messages, period_days=14, timezone_name="America/Sao_Paulo")
```

Metricas retornadas:

- total de consultas de usuarios;
- total de usuarios atendidos no periodo;
- total de conversas ativas no periodo;
- total de mensagens no periodo;
- total de respostas do assistente;
- total de respostas com sucesso;
- total de respostas com erro;
- taxa de sucesso;
- tempo medio total;
- p95 do tempo total;
- tempo medio de busca no Pinecone, quando disponivel;
- p95 da busca no Pinecone, quando disponivel;
- tempo medio de geracao pelo LLM, quando disponivel;
- p95 de geracao pelo LLM, quando disponivel;
- pico de uso por hora;
- volume diario;
- distribuicao por horario;
- perguntas recorrentes;
- indicadores de qualidade dos dados.

## 5. Drill down do volume diario

Foi acrescentado drill down em cada item de `daily_volume`.

Cada dia passou a incluir:

```json
{
  "date": "2026-06-03",
  "label": "03/06",
  "count": 10,
  "users_total": 3,
  "users": [],
  "queries_total": 10,
  "queries": []
}
```

Campos de `users`:

- `uid`;
- `label`;
- `count`.

O `label` do usuario e montado com prioridade para:

1. `display_name`;
2. `email`;
3. identificador curto do `uid`.

Campos de `queries`:

- `time`;
- `user_label`;
- `question`;
- `conversation_id`.

Limites operacionais do drill down:

- ate `8` usuarios por dia no payload;
- ate `8` consultas recentes por dia no payload;
- o frontend exibe ate `5` usuarios e ate `4` consultas no tooltip, para manter legibilidade.

## 6. Frontend do analytics

Foi criada tela propria:

```text
CORA/frontend/src/components/AnalyticsDashboard.jsx
CORA/frontend/src/components/AnalyticsDashboard.css
```

Integrações no app:

```text
CORA/frontend/src/App.jsx
CORA/frontend/src/App.css
CORA/frontend/src/components/Sidebar.jsx
CORA/frontend/src/components/Sidebar.css
```

Funcionalidades da tela:

- cards de consultas realizadas, usuarios atendidos, tempo medio e taxa de sucesso;
- secao de tempo de resposta;
- grafico de volume diario dos ultimos `14` dias;
- grade de horarios de maior uso;
- lista de perguntas mais recorrentes;
- botao de atualizar;
- estado de carregamento;
- estado de erro;
- indicacao quando tempos separados de Pinecone e LLM ainda nao existem no historico antigo.

O acesso ao painel foi adicionado na sidebar por meio de icone `BarChart3`, posicionado no rodape, imediatamente a esquerda do botao de alternancia de tema claro/escuro.

## 7. Correcao de rolagem

A primeira versao da tela de analytics carregava o painel, mas a rolagem nao funcionava adequadamente.

Correcoes realizadas:

- `main-content.analytics-active` passou a ter `height: 100vh`;
- `.analytics-shell` passou a ter `height: 100vh`;
- `.analytics-shell` passou a usar `overflow-y: auto`;
- foi mantido `min-height: 0` para permitir scroll interno;
- foram adicionadas propriedades de rolagem touch e contencao de overscroll.

Arquivos:

```text
CORA/frontend/src/App.css
CORA/frontend/src/components/AnalyticsDashboard.css
```

## 8. Tooltip e drill down visual

Foi implementado tooltip no hover e no foco de teclado das barras de volume diario.

Comportamento:

- ao passar o mouse sobre uma barra, aparece painel compacto com dados do dia;
- o painel mostra total de consultas, usuarios e amostras das consultas;
- quando ha mais itens que o limite visual, aparece indicador de itens adicionais;
- barras nas extremidades usam posicionamento especial para reduzir risco de corte lateral;
- foco por teclado tambem aciona o tooltip.

O tooltip nao abre modal e nao altera a navegacao do usuario.

## 9. Persistencia de tempos operacionais

As novas respostas do assistente passaram a incluir metadados de analytics, quando disponiveis:

```json
{
  "analytics": {
    "total_seconds": 0,
    "pinecone_seconds": 0,
    "llm_seconds": 0,
    "retrieval_mode": "pergunta_ampla",
    "sources_found": 0
  }
}
```

Arquivos relacionados:

```text
CORA/backend/src/agents/simple_research_agent.py
CORA/backend/main.py
CORA/frontend/src/App.jsx
```

Observacao: historico anterior a esta entrega pode ter apenas `duracao` total. Por isso, o painel mostra tempos separados de Pinecone e LLM apenas quando esses campos ja estiverem presentes em consultas novas.

## 10. Testes e validacoes

Foi criado teste especifico para a agregacao de analytics:

```text
CORA/backend/tests/test_analytics_metrics.py
```

O teste cobre:

- filtro exclusivo do namespace `notas_conflito_interesse`;
- exclusao de conversas que nao pertencem ao C.O.R.A.;
- contagem de consultas, usuarios, conversas e taxa de sucesso;
- calculo de tempos total, Pinecone e LLM;
- geracao de drill down diario com usuario e consulta;
- consolidacao de perguntas recorrentes somente quando ha repeticao.

O workflow de validacao passou a incluir esse teste:

```text
CORA/.github/workflows/cora-ci.yml
```

Validacoes executadas localmente nesta etapa:

```text
npm run build
uv run --with pytest python -m pytest tests/test_analytics_metrics.py
python3 -m py_compile backend/src/analytics/metrics.py
git diff --check
```

Tambem foi reconstruida a imagem Docker local e confirmado o healthcheck:

```text
http://localhost:8081/api/health
```

Resultado observado no healthcheck:

```text
status: healthy
assistant: C.O.R.A.
knowledge_namespace: notas_conflito_interesse
auth_provider: firebase
history_store: firestore
memory_store: redis
```

## 11. Estado atual

Ao final desta etapa de junho de 2026, o C.O.R.A. possui um painel de analytics funcional, autenticado e alimentado pelo Firestore.

O painel consolida dados de todos os usuarios autenticados registrados no Firestore, desde que as conversas pertençam ao C.O.R.A. e ao namespace `notas_conflito_interesse`.

O ambiente local em Docker foi atualizado e permanece disponivel em:

```text
http://localhost:8081
```

## 12. Proximas evolucoes recomendadas

Recomendacoes tecnicas:

- avaliar se o painel deve ser restrito por `ANALYTICS_ALLOWED_EMAILS` antes de exposicao ampla;
- adicionar seletor de periodo no frontend, por exemplo `7`, `14`, `30`, `60` e `90` dias;
- avaliar pagina dedicada para detalhamento completo de um dia, caso o tooltip fique pequeno para uso real;
- monitorar custo e latencia da leitura global do Firestore conforme o volume de usuarios crescer;
- considerar agregacoes precomputadas no futuro, caso a leitura global passe a ficar custosa;
- revisar politica de exposicao das perguntas no analytics, pois o painel mostra amostras de consultas realizadas por usuarios autenticados.
