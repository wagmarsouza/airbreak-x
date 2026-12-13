# airbreak-x

**Patches documentados, fontes e evidências de pesquisa para o firmware SX567-0401.**

[English](README.md) · [Guia de uso](docs/getting-started.md) · [Compatibilidade por hash](docs/compatibility.md) · [Validação](docs/validation.md) · [Diferenças de cada patch](docs/patch-differences.pt-BR.md)

Coleção de patches do projeto: organização dos menus iVAPS, integração do Learn Targets, personalização da interface e extensões experimentais de terapia. Cada pacote documenta suas alterações, a imagem exata de entrada e as evidências disponíveis. Learn Targets e a organização dos menus iVAPS são desenvolvimentos deste projeto; componentes incorporados recebem crédito somente onde utilizados.

> Pesquisa experimental em firmware de dispositivo médico. Checksums, testes em arquivos e emuladores não demonstram segurança clínica ou entrega correta de pressão no aparelho. Nenhuma validação clínica é afirmada. Os modos experimentais HFT e PCV não são implementações validadas para suporte de vida.

## Pacotes

| Pacote | Finalidade |
|---|---|
| [All languages](patches/All%20languages/README.md) | Seleção de idiomas e variantes de pacotes de tradução. |
| [APAP F&P](patches/APAP%20F%26P/README.md) | Reconstrução experimental da resposta de pressão e comportamento inspirado no SensAwake. |
| [APAP Lowenstein](patches/APAP%20Lowenstein/README.md) | Resposta APAP experimental e alívio inspirado no softPAP. |
| [Auto Light](patches/Auto%20Light/README.md) | Controle persistente da iluminação automática da tela e dos botões. |
| [Base iVAPS+AutoEPAP](patches/Base%20iVAPS%2BAutoEPAP/README.md) | Empacotamento das imagens-base derivadas do airbreak-plus. |
| [Col Pallete](patches/Col%20Pallete/README.md) | Seleção da paleta de cores azul/rosa. |
| [Full iVAPS+AutoEPAP](patches/Full%20iVAPS%2BAutoEPAP/README.md) | Organização do menu iVAPS, valores-alvo e prévia ao editar. Com o Learn Targets, em [um patch único com o bloco inteiro](patches/Full%20iVAPS%2BAutoEPAP/with_learn_targets/README.md). |
| [HFT](patches/HFT/README.md) | Prova de conceito de alto fluxo; não equivale a converter o aparelho em Lumis HFT. |
| [KairosPAP](patches/KairosPAP/README.md) | Camada de conforto inspirada no KPAP e ajustes dos registros de pressão. |
| [Learn Targets](patches/Learn%20Targets/README.md) | Interface e integração para o mecanismo de aprendizado existente no firmware. Vai junto com o menu Full iVAPS: veja o patch único lá. |
| [PCV](patches/PCV/README.md) | Ventilação controlada por pressão experimental, com alvo de volume opcional. |
| [Permode](patches/Permode/README.md) | Layout da tela acompanha a mudança de modo sem reiniciar. |
| [Ramp Auto](patches/Ramp%20Auto/README.md) | Extensão do comportamento de rampa automática para outros modos. |
| [Res Hour Counter](patches/Res%20Hour%20Counter/README.md) | Zeragem dos contadores de horas com confirmação; altera o histórico de uso. |
| [Roof 12cmH2O](patches/Roof%2012cmH2O/README.md) | Seleção do teto de resposta a apneias obstrutivas no AutoSet For Her. |
| [Sd_Relief](patches/Sd_Relief/README.md) | Patch independente de registro de alívio no SD, já substituído; histórico. |
| [_previous_build_v14_v15](patches/_previous_build_v14_v15/README.md) | Versões históricas dos menus/Learn Targets, com alocação anterior em flash. |

## Como começar

```sh
git clone https://github.com/wagmarsouza/airbreak-x.git
cd airbreak-x
python tools/verify_repository.py
python "patches/Base iVAPS+AutoEPAP/apply_patch.py" --list
```

Cada variante exige uma imagem de entrada com hash exato. Não aplique todos os patches em sequência por ordem de pasta. Consulte a tabela de compatibilidade e o README específico. As ferramentas de aplicação produzem arquivos; não fazem a gravação no aparelho.

A pasta original foi preservada. A cópia publicada mantém a organização interna dos pacotes, substitui o nome de usuário da estação por `USER` em textos e omite o arquivo de gravações respiratórias do SD e o log local. Os binários de payload não foram alterados. Os relatórios antigos continuam sendo evidências históricas; a validação desta publicação está documentada separadamente.

Os nomes F&P, Löwenstein e KairosPAP indicam inspiração ou reconstrução experimental, não equivalência certificada aos algoritmos proprietários. Não estão incluídos firmwares completos de fábrica nem dados pessoais de terapia.

Licenças e créditos: [proveniência](docs/provenance.md). Os materiais originais sem licença explícita não receberam uma licença geral nova nesta publicação.
