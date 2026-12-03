"""Simulacao offline RAEL / backtracking, NASA POWER agosto 2026 UTC, modulo de 650 Wp, Juiz de Fora.

Usa medias horarias como forcemento meteorologico, nao observacoes por minuto.
GPL-3.0-or-later, mesma licenca do prototipo RAEL.
"""
from pathlib import Path
from datetime import datetime,timedelta,timezone
from functools import lru_cache
from collections import Counter
import sys,json,csv,math,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import modelo as m

ROOT=Path(__file__).resolve().parent


def write_csv(name,rows):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def run():
    data=json.loads((ROOT/'consulta_disponibilidade_2026.json').read_text(encoding='utf8'))
    params=data['properties']['parameter']
    local=timezone(timedelta(hours=-3))
    start=datetime(2026,8,1,tzinfo=timezone.utc)
    stop=datetime(2026,9,1,tzinfo=timezone.utc)
    c=m.Config(area_m2=3.25)  # Mesmo modulo e custos sinteticos do prototipo anterior.
    original=m.solar_position
    m.solar_position=lru_cache(maxsize=30000)(original)
    def raw(t):
        k=t.astimezone(timezone.utc).strftime('%Y%m%d%H')
        vals={n:v[k] for n,v in params.items()}
        if any(not math.isfinite(x) or x==-999 for x in vals.values()):
            raise ValueError('Dado meteorologico ausente: '+k)
        return vals
    def weather(t,s):
        r=raw(t)
        dni=r['ALLSKY_SFC_SW_DNI'];dhi=r['ALLSKY_SFC_SW_DIFF']
        if min(dni,dhi)<0: raise ValueError('Irradiancia negativa')
        # Wh/m2 em intervalo de 1 h equivale numericamente a potencia media W/m2.
        # Constantes dentro de cada hora; GHI consistente com a geometria instantanea.
        return m.Weather(t,dni,dhi,dni*max(0,s.up)+dhi)
    states={name:dict(angle=0.,last=None) for name in ['soltrack_backtracking','rael']}
    daily=[]; minute_rows=[]; weather_rows=[]
    for day in range(31):
        totals={n:dict(gross_wh=0.,motor_wh=0.,movements=0,travel_deg=0.,modes=Counter()) for n in states}
        ghi_raw=ghi_model=0.
        for i in range(1440):
            t=start+timedelta(days=day,minutes=i)
            s=m.solar_position(t,c);w=weather(t,s)
            mids=[]
            for sec in (5,15,25,35,45,55):
                tm=t+timedelta(seconds=sec);sm=m.solar_position(tm,c)
                mids.append((sec,sm,weather(tm,sm)))
            r=raw(t)
            ghi_raw+=r['ALLSKY_SFC_SW_DWN']/60
            ghi_model+=sum(x[2].ghi for x in mids)/360
            weather_rows.append(dict(time_local=t.astimezone(local).isoformat(),
                dni_hourly_wm2=w.dni,dhi_hourly_wm2=w.dhi,
                ghi_original_hourly_wm2=r['ALLSKY_SFC_SW_DWN'],ghi_reconstructed_wm2=w.ghi,
                temperature_air_c=r['T2M'],pressure_kpa=r['PS']))
            for name,state in states.items():
                current=state['angle']
                if name=='rael':
                    d=m.decide(t,current,w,c,last_move=state['last'])
                else:
                    target=m.backtracking(s,c) if s.elevation_deg>=c.min_elevation_deg else 0.
                    move=abs(target-current)>=c.deadband_deg
                    d=m.Decision('BASELINE',target if move else current,move)
                actual=m.motion(current,d.target_deg,60,c)
                distance=abs(actual-current);used=m.motor_cost(current,actual,c)
                gen=sum(m.power(m.motion(current,d.target_deg,sec,c),sm,wm,c)*10/3600
                        for sec,sm,wm in mids)
                state['angle']=actual
                if distance>1e-9: state['last']=t
                v=totals[name]
                v['gross_wh']+=gen;v['motor_wh']+=used;v['travel_deg']+=distance
                v['movements']+=int(distance>1e-9);v['modes'][d.mode]+=1
                minute_rows.append(dict(time_local=t.astimezone(local).isoformat(),strategy=name,
                    elevation_deg=s.elevation_deg,angle_start_deg=current,angle_end_deg=actual,
                    target_deg=d.target_deg,mode=d.mode,gross_wh=gen,motor_wh=used,net_wh=gen-used))
        date=(start+timedelta(days=day)).date().isoformat()
        for n,v in totals.items():
            daily.append(dict(date=date,strategy=n,gross_wh=v['gross_wh'],motor_wh=v['motor_wh'],
                net_wh=v['gross_wh']-v['motor_wh'],movements=v['movements'],travel_deg=v['travel_deg'],
                fault_minutes=v['modes']['FAULT_HOLD'],fallback_minutes=v['modes']['ASTRO_FALLBACK'],
                ghi_original_wh_m2=ghi_raw,ghi_reconstructed_wh_m2=ghi_model))
        if day%7==0 or day==30: print('Concluido',date,flush=True)
    summary=[]
    for n in states:
        r=[x for x in daily if x['strategy']==n]
        summary.append(dict(strategy=n,**{k:sum(x[k] for x in r) for k in
            ['gross_wh','motor_wh','net_wh','movements','travel_deg','fault_minutes','fallback_minutes']}))
    meta=dict(year=2026,month=8,latitude=c.latitude,longitude=c.longitude,
              timezone='UTC-03:00',aggregation_timezone='UTC',start_local='2026-07-31T21:00:00-03:00',
              end_exclusive_local='2026-08-31T21:00:00-03:00',minutes=31*1440,
              solar_2026_available=True,module_nominal_wp=650,source_header=data['header'],
              source_sha256=hashlib.sha256((ROOT/'consulta_disponibilidade_2026.json').read_bytes()).hexdigest(),
              source_url='https://power.larc.nasa.gov/api/temporal/hourly/point',
              forcing='DNI e DHI horarios constantes; GHI reconstruida por DNI*sin(h)+DHI',
              config=c.__dict__,results=summary,
              ghi_original_kwh_m2=sum(x['ghi_original_wh_m2'] for x in daily[::2])/1000,
              ghi_reconstructed_kwh_m2=sum(x['ghi_reconstructed_wh_m2'] for x in daily[::2])/1000)
    assert len(minute_rows)==89280 and len(weather_rows)==44640 and len(daily)==62
    assert all(abs(x['angle_end_deg'])<=c.limit_deg for x in minute_rows)
    assert all(abs(x['gross_wh']-x['motor_wh']-x['net_wh'])<1e-9 for x in daily)
    write_csv('resultados_por_minuto.csv',minute_rows)
    write_csv('resultados_diarios.csv',daily)
    write_csv('meteorologia_aplicada.csv',weather_rows)
    (ROOT/'resumo.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding='utf8')
    print(json.dumps(meta,indent=2,ensure_ascii=False),flush=True)


if __name__=='__main__':run()
