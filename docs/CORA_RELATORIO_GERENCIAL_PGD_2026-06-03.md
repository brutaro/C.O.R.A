# Relatorio gerencial para PGD - C.O.R.A.

Periodo de referencia: junho de 2026

Este documento registra apenas as entregas realizadas em junho de 2026 ate 03/06/2026.

## 1. Identificacao da demanda

A demanda consistiu na criacao de um painel de analytics para o C.O.R.A., assistente de inteligencia artificial voltado a consultas sobre conflito de interesses.

O objetivo foi permitir acompanhamento gerencial do uso do assistente, com dados consolidados de todos os usuarios autenticados registrados no Firebase/Firestore, sem limitar a visualizacao ao usuario que esta logado no momento.

## 2. Objetivo do trabalho realizado

O trabalho teve como objetivo disponibilizar uma visao auditavel do uso do C.O.R.A., com indicadores de volume, usuarios atendidos, tempo de resposta, taxa de sucesso, horarios de maior uso e perguntas mais recorrentes.

Tambem foi entregue uma experiencia visual semelhante a um painel de acompanhamento, com identidade propria do C.O.R.A. e acesso direto pelo frontend da aplicacao.

## 3. Entregas realizadas

Foi criado um painel de analytics dentro da propria aplicacao do C.O.R.A.

O acesso ao painel foi adicionado na barra lateral, por meio de um novo icone posicionado ao lado do botao de alternancia entre modo claro e modo escuro.

O painel passou a apresentar indicadores de acompanhamento, incluindo:

- quantidade de consultas realizadas;
- quantidade de usuarios atendidos;
- quantidade de conversas registradas;
- quantidade de mensagens no periodo;
- tempo medio de resposta;
- taxa de sucesso;
- volume diario de consultas;
- horarios de maior uso;
- perguntas mais recorrentes.

Foi implementada a leitura global dos dados do Firestore. Com isso, as metricas consideram todos os usuarios do C.O.R.A., e nao apenas o usuario logado.

Foi preservada a separacao da base do C.O.R.A., mantendo o uso exclusivo do namespace `notas_conflito_interesse`.

Foi criada uma camada de seguranca para que o painel exija autenticacao antes de exibir dados de uso.

Foi acrescentado registro de tempos operacionais nas novas consultas, permitindo evoluir a analise de tempo total, busca documental e geracao da resposta pelo modelo.

Foi corrigido o comportamento de rolagem da tela de analytics, garantindo navegacao adequada pelo painel completo.

Foi implementado drill down no grafico de volume diario. Ao posicionar o mouse sobre uma barra, o painel mostra os usuarios que utilizaram o assistente naquele dia e, quando ha espaco visual, exemplos das consultas realizadas.

## 4. Resultados obtidos

O C.O.R.A. passou a contar com uma area de analytics funcional e integrada ao frontend.

O painel permite observar o uso geral do assistente, identificar dias de maior movimento, verificar horarios de maior demanda e acompanhar perguntas que se repetem.

A entrega tambem melhora a capacidade de acompanhamento gerencial, pois fornece indicadores de uso em formato visual e acessivel.

O drill down no volume diario torna a analise mais util, pois permite sair de uma visao apenas numerica e visualizar quais usuarios utilizaram o assistente e quais consultas foram feitas em determinado dia.

## 5. Beneficios para a gestao

As entregas de junho trazem os seguintes beneficios:

- maior visibilidade sobre o uso real do assistente;
- acompanhamento consolidado de todos os usuarios;
- melhor identificacao de periodos de maior demanda;
- melhor entendimento das perguntas mais frequentes;
- possibilidade de avaliar desempenho percebido pelo usuario;
- apoio a decisoes sobre priorizacao de melhorias;
- maior capacidade de prestacao de contas sobre uso e evolucao da ferramenta.

## 6. Controles e cuidados adotados

Foram adotados cuidados para manter a coerencia da solucao:

- uso do Firebase/Firestore como fonte do historico e dos dados de analytics;
- manutencao da separacao do C.O.R.A. em relacao a outros assistentes;
- filtro pelo namespace `notas_conflito_interesse`;
- exibicao do painel somente para usuarios autenticados;
- tratamento de historico antigo que ainda nao possui tempos separados de busca documental e geracao pelo modelo;
- limitacao da quantidade de itens exibidos no drill down para preservar legibilidade.

## 7. Validacoes executadas

Foram realizadas validacoes para confirmar a entrega:

- construcao do frontend;
- teste automatizado das metricas de analytics;
- verificacao de sintaxe da camada de metricas;
- checagem de consistencia dos arquivos alterados;
- reconstrucao do ambiente Docker local;
- verificacao do indicador de saude da aplicacao;
- confirmacao de que o endpoint de analytics exige autenticacao.

## 8. Estado atual da entrega

Em junho de 2026, o C.O.R.A. passa a contar com painel de analytics em funcionamento no ambiente local integrado.

O painel ja permite acompanhar os principais indicadores de uso e possui drill down no volume diario de consultas.

## 9. Proximas etapas recomendadas

Como proximas etapas, recomenda-se:

- avaliar se o acesso ao painel deve ficar restrito a usuarios autorizados;
- incluir seletor de periodo para facilitar analises de curto e medio prazo;
- acompanhar se o drill down atende ao uso real ou se sera necessaria uma tela detalhada por dia;
- monitorar crescimento do volume de dados no Firestore;
- seguir evoluindo os indicadores conforme novas necessidades de gestao forem identificadas.
