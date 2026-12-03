# RAEL para posicionamento de rastreadores solares

Código e simulações do TCC de Pedro José Guimarães Coelho, *Desenvolvimento e avaliação do RAEL como política de posicionamento por energia líquida para rastreadores solares* (Engenharia de Software, UniAcademia). O SolTrack calcula a posição solar. A função `decide`, em [modelo.py](modelo.py), escolhe se o rastreador deve se mover e qual ângulo solicitar. A decisão considera a irradiância, a geometria das fileiras e o custo estimado de atuação.

## Conferir os resultados do artigo

O estudo usa um módulo equivalente de 650 Wp em Juiz de Fora, representado por 3,25 m² de área ativa e eficiência de 20%. Os custos do motor são hipóteses da simulação. Cada comparação usa os mesmos dados ambientais para as duas políticas.

| Ensaio de 650 Wp | Referência geométrica | RAEL | Variação líquida |
|---|---:|---:|---:|
| Agosto de 2026 (mês UTC, Tabela 5) | 93,011 kWh | 93,287 kWh | +0,297% |
| Outubro de 2025 (mês local, UTC−3) | 108,502 kWh | 109,510 kWh | +0,930% |

Na Tabela 5, a referência registrou 10.344 partidas e o RAEL, 3.217. O balanço considera a geração simulada menos a energia estimada do motor. No dia sintético de 20/03/2026, a variação foi −0,641% no cenário claro, +7,696% no difuso e +0,313% no variável.

- [Tabela 5 e configuração de agosto](experimentos_650Wp/agosto/resumo.json) e [resultados por dia](experimentos_650Wp/agosto/resultados_diarios.csv).
- [Fração difusa e saldo diário de agosto](experimentos_650Wp/agosto/fracao_difusa_diaria.csv). A fração é a irradiação difusa diária dividida pela global horizontal original da NASA POWER. Nas datas em que superou 50%, o RAEL obteve maior saldo em 12 de 12 dias. Essa associação descreve a amostra simulada.
- [Resultados de outubro](experimentos_650Wp/outubro/resumo.json) e [cenários sintéticos de 650 Wp](experimentos_650Wp/sinteticos/resultados_sinteticos.json).
- [Resultados dos testes e comparação com a pvlib](validacao.json). O arquivo registra 14 testes e a comparação de 358 posições solares com o Solar Position Algorithm.

## Reproduzir no Windows

Use Python 3.12 e abra um terminal PowerShell na raiz do repositório. Instale as dependências em um ambiente virtual.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-validacao.txt
```

Execute a suíte para verificar os requisitos e a comparação astronômica.

```powershell
.\.venv\Scripts\python.exe validar.py
```

Para reproduzir o estudo principal e a análise diária, execute os dois comandos abaixo, nessa ordem. Os scripts leem as respostas horárias da NASA POWER arquivadas no repositório e gravam os CSVs e o resumo na mesma pasta do ensaio.

```powershell
.\.venv\Scripts\python.exe experimentos_650Wp/agosto/simular_agosto_650W.py
.\.venv\Scripts\python.exe experimentos_650Wp/agosto/analisar_dias.py
```

Para reproduzir os dois ensaios complementares do artigo, use os programas destas pastas.

```powershell
.\.venv\Scripts\python.exe experimentos_650Wp/outubro/simular_outubro.py
.\.venv\Scripts\python.exe experimentos_650Wp/sinteticos/simular.py
```

## Exemplo de uma decisão

```python
from datetime import datetime, timezone
from modelo import Config, Weather, decide, solar_position

config = Config(area_m2=3.25, efficiency=0.20)
instante = datetime(2026, 3, 20, 13, tzinfo=timezone.utc)
sol = solar_position(instante, config)
tempo = Weather(instante, dni=700, dhi=100, ghi=700 * sol.up + 100)
print(decide(instante, current=0.0, w=tempo, c=config))
```

Com os dados acima, o estado esperado é `ENERGY_MOVE` e o destino é 31°. A saída contém a referência angular e o motivo da decisão. A integração com um motor físico permanece fora do escopo.

## Histórico e origem do código

O programa [simular.py](simular.py) e os resultados sintéticos na raiz conservam o experimento inicial com 400 Wp. [Modelo_astronomico_RAEL.md](Modelo_astronomico_RAEL.md) documenta essa etapa. Os ensaios da versão apresentada à banca estão em [experimentos_650Wp](experimentos_650Wp/).

O código do RAEL é distribuído sob GPL-3.0-or-later, conforme [COPYING](COPYING). A cópia legada do [SolTrack](https://github.com/MarcvdSluys/SolTrack) corresponde ao commit `5f296faf20ffdfee331bf5297e4cf71fb181faf9`. As licenças e o arquivo de origem acompanham a pasta [vendor](vendor/).