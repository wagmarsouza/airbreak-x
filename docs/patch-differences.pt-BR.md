# O que cada patch acrescenta

Esta tabela descreve a alteração em relação à **imagem de entrada de cada variante**, não uma comparação com outros repositórios. Os detalhes de implementação e endereços estão no README de cada pacote. A descrição funcional não constitui validação clínica.

| Pacote | Situação na entrada | Alteração documentada |
|---|---|---|
| Base iVAPS+AutoEPAP | Imagem stock específica SX567-0401 | Produz as imagens-base ASV ou ForHer usadas pelos demais pacotes. É um pacote de integração que incorpora componentes preexistentes, creditados na documentação específica. |
| Full iVAPS+AutoEPAP | Menu da imagem-base | Reorganiza os itens iVAPS, Height/Height Units e o bloco Target Va/MV/Vt/Vt/kg; ajusta seleção, formatação e prévia durante a edição. Desenvolvimento deste projeto. |
| Learn Targets | Motor de aprendizado existente sem a integração completa de interface descrita | Adiciona o item Learn Targets, a tela com contagem e Stop Learning, Targets Learnt e Accept/Cancel; integra os caminhos necessários do motor existente. Desenvolvimento deste projeto. |
| Permode | Layout escolhido na inicialização | Atualiza imediatamente o layout da tela ao mudar o modo de terapia. |
| Ramp Auto | Opção Auto disponível, mas comportamento incompleto em determinados modos | Integra a espera/detecção de início do sono e a rampa nos modos adicionais documentados. |
| Roof 12cmH2O | Teto da resposta a apneias obstrutivas no AutoSet For Her | Acrescenta controle On/Off desse teto; não descreve uma mudança das respostas a ronco ou limitação de fluxo. |
| Col Pallete | Paleta determinada pela imagem/variante | Acrescenta seleção persistente Blue/Pink na interface. |
| Auto Light | Temporização de escurecimento e desligamento | Acrescenta opção persistente para manter a iluminação ligada. |
| All languages | Idiomas oferecidos conforme configuração | Modifica a seleção de idiomas e inclui variantes de pacotes de tradução; a cobertura exata depende da variante. |
| KairosPAP | Controle original sem a camada de conforto deste pacote | Adiciona a camada experimental KPAP e os ajustes documentados nos registros de pressão expiratória. Revisão de 2026-12-12: o alívio acompanha a respiração em curso, sem relógio; a linha expiratória do cartão SD fica contínua; KPAP e EPR não agem juntos (o último ajuste gravado vence). |
| APAP Lowenstein | Resposta APAP da imagem de entrada | Introduz regras experimentais de resposta de pressão e alívio softPAP; inclui registro do alívio no SD nas revisões atuais. Revisão de 2026-12-12: o apoio inspiratório do softPAP 3 acompanha o fluxo da inspiração; a linha de pressão do cartão SD sobe só enquanto esse apoio age; softPAP e KPAP não agem juntos no modo APAP (o último ajuste gravado vence). |
| APAP F&P | Resposta AutoSet da imagem de entrada | Introduz um modo APAP experimental, regras de resposta de pressão e opção SensAwake; inclui registro do alívio no SD nas revisões atuais. Revisão de 2026-12-12: SensAwake também em AutoSet, AutoSet for Her e APAP, uma escolha por modo, nascendo desligado; corrigida a descida que ficava parada com pressão mínima de 4 cmH2O. |
| PCV | Modos existentes sem a seleção PCV deste pacote | Adiciona seleção PCV e alvo de volume opcional, conforme as regras e limitações descritas no pacote. |
| HFT | Modos existentes sem a prova de conceito HFT | Adiciona seleção e controle experimental de alto fluxo; não demonstra equivalência funcional a um dispositivo dedicado. Revisão de 2026-12-12: o bloco de quatro linhas do iVAPS mantém a tabela de fábrica, o que devolve a seleção em bloco e a prévia ao editar no modo iVAPS. |
| Res Hour Counter | Contadores acumulados de uso | Acrescenta zeragem dos três contadores com confirmação. Zerar não renova componentes nem demonstra a condição do motor. |
| Sd_Relief | Variante histórica sem registro separado do alívio | Corrige esse registro na variante antiga. Está substituído pelas rotinas incorporadas nos pacotes atuais; não aplicar sobre elas. |
| _previous_build_v14_v15 | Builds históricos dos menus e Learn Targets | Preserva os pacotes anteriores para rastreabilidade, com alocação antiga do código em flash. |

## Como selecionar uma variante

1. Consulte o hash de entrada no `patch.json` e na [tabela de compatibilidade](compatibility.md).
2. Leia as revisões mais recentes do README do pacote; seções históricas podem registrar hashes antigos.
3. Verifique os conflitos, dependências e a abrangência dos testes.
4. Uma transição válida por hash não significa que um conjunto arbitrário de patches possa ser combinado.

O [relatório de validação](validation.md) separa a verificação desta publicação dos testes históricos registrados em cada pacote.
