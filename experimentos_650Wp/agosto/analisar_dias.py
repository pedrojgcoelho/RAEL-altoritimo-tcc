"""Analise descritiva diaria em UTC, usando os CSVs da simulacao de agosto."""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

pasta = Path(__file__).resolve().parent

def ler(nome):
    with (pasta / nome).open(encoding="utf-8-sig", newline="") as arquivo:
        yield from csv.DictReader(arquivo)

def main():
    radiacao = defaultdict(lambda: [0.0, 0.0])
    for linha in ler("meteorologia_aplicada.csv"):
        instante = datetime.fromisoformat(linha["time_local"])
        dia = instante.astimezone(timezone.utc).date().isoformat()
        radiacao[dia][0] += float(linha["dhi_hourly_wm2"]) / 60
        radiacao[dia][1] += float(linha["ghi_original_hourly_wm2"]) / 60

    energia = defaultdict(dict)
    for linha in ler("resultados_diarios.csv"):
        energia[linha["date"]][linha["strategy"]] = float(linha["net_wh"])

    grupos = {True: [], False: []}
    with (pasta / "fracao_difusa_diaria.csv").open("w", encoding="utf-8-sig", newline="") as arquivo:
        saida = csv.writer(arquivo)
        saida.writerow(["data_UTC", "dhi_Wh_m2", "ghi_original_Wh_m2", "fracao_difusa", "diferenca_RAEL_menos_referencia_Wh"])
        for dia, (difusa, global_original) in sorted(radiacao.items()):
            fracao = difusa / global_original
            saldo = energia[dia]["rael"] - energia[dia]["soltrack_backtracking"]
            saida.writerow([dia, difusa, global_original, fracao, saldo])
            grupos[fracao > 0.5].append(saldo)

    for predomina, saldos in grupos.items():
        condicao = "> 50%" if predomina else "<= 50%"
        ganhos = sum(s > 0 for s in saldos)
        print(f"Fração difusa {condicao}: {ganhos}/{len(saldos)} dias com vantagem; média {mean(saldos):.2f} Wh/dia.")

if __name__ == "__main__":
    main()

