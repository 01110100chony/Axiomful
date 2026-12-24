# AXIOM · Guia de uso

O AXIOM responde se a probabilidade de um estado ultrapassa um limiar, levando em conta que a calibração também foi estimada com uma amostra finita. O resultado inclui um certificado que outra pessoa pode conferir sem repetir a otimização.

## Comece com um exemplo

Use Python 3.12 em um ambiente virtual. No PowerShell, execute os comandos a seguir.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
~~~

No Linux, use os seguintes comandos.

~~~sh
python3.12 -m venv .venv
. .venv/bin/activate
~~~

Na pasta do código-fonte, execute `python -m pip install .`. Se recebeu o pacote de distribuição, instale o arquivo com `python -m pip install axiom_inference-0.29.0-py3-none-any.whl`. A instalação pode baixar NumPy e SciPy. Os cálculos são locais. Em um diretório de trabalho, use

~~~sh
axiom --version
axiom demo --out amostra
axiom verify amostra/certificate.json --counts amostra/counts.json --target 3 --alpha 0.05 --threshold 0.45
~~~

O programa cria a pasta amostra com as contagens, o certificado e o relatório. Escolha um nome novo para cada execução. Também é possível usar `python -m axiom` no lugar de `axiom`.

Nesse exemplo sintético, o intervalo calculado vai de **44,2579% a 50,7053%**, com arredondamento para fora. Como ele inclui 45%, o resultado é inconclusivo. Para conferir o mesmo intervalo sem instalar o pacote, extraia o kit portátil e execute da pasta que contém standalone e examples

~~~sh
python -I -S standalone/verify.py examples/certificate.json --counts examples/counts.json --target 3 --alpha 0.05 --threshold 0.45
~~~

## Usar contagens próprias

Em um experimento binário com 1.000 observações da fonte e 1.000 por estado de calibração, o arquivo entrada.json poderia conter

~~~json
{"y":[790,210],"cal":[[960,40],[40,960]]}
~~~

Cada linha corresponde a um resultado observado. Cada coluna de cal corresponde ao estado preparado. A primeira coluna indica 960 leituras zero e 40 leituras um quando se preparou o estado zero. Os índices começam em zero. Defina a pergunta, os tamanhos amostrais e o orçamento de erro antes de ver os dados. Use ponto decimal nos parâmetros.

~~~sh
axiom infer entrada.json --target 0 --threshold 0.5 --alpha 0.05 --out prova.json
axiom verify prova.json --counts entrada.json --target 0 --threshold 0.5 --alpha 0.05
~~~

Confira o estado-alvo, o desenho, o orçamento e o campo counts_matched. O par outward arredonda os limites para leitura. Os campos lower e upper preservam os valores exatos.

| Resposta | Interpretação |
|---|---|
| above | O limite inferior excede o limiar. |
| at_or_below | O limite superior é menor ou igual ao limiar. |
| inconclusive | Os dados permitem ambas as respostas. |

Uma decisão inconclusiva é um resultado válido. O código de saída 2 indica entrada, arquivo ou verificação inválida. O código 3 indica que a inferência numérica falhou. Preserve os registros originais para conferir o certificado.

## Se você tem eventos ou suspeita de mudança

- Para registros CSV com plano de aquisição, use `axiom analyze` e depois `axiom check`. A análise valida os nomes e tamanhos das amostras.
- Se houver calibrações históricas e controles atuais, `axiom guard` avalia a mudança em duas etapas predefinidas.
- Se uma fonte independente puder recuperar os comandos dos eventos reais, `axiom verification draw` sorteia as posições e `axiom verification audit` compara a aquisição com a calibração. O lote observado e o processo gerador são alvos diferentes.
- Se a preocupação for o erro entre decisões emitidas, consulte `axiom selective --help`. A margem de erro por experimento não se transfere automaticamente para esse subconjunto.

O certificado verifica a conta sob hipóteses declaradas. Calibração representativa, origem dos registros, rótulos e estabilidade do detector dependem de evidência experimental. Os dados da IBM usados neste trabalho são arquivados. O software é destinado a pesquisa e ainda não passou por qualificação prospectiva de hardware.

No repositório, consulte o README para os formatos, RESEARCH.md para as experiências e docs/release-readiness.md para o processo de validação.
