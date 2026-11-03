"""Previsión de ingresos y clientes con Holt-Winters (traslada a la web las gráficas de Prediccion_de_demanda/prediccion.ipynb)."""
from pathlib import Path
import json, sys, warnings
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

ROOT = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data/reservas.csv'
df = pd.read_csv(source, parse_dates=['fecha_llegada'])
# Igual que en el resto de la web: solo estancias Completadas (el notebook usaba cancelada == 0, que incluye no-shows).
completed = df[df.estado_reserva.eq('Completada')]
months = pd.date_range(df.fecha_llegada.min().to_period('M').to_timestamp(), df.fecha_llegada.max().to_period('M').to_timestamp(), freq='MS')
HORIZON, TEST = 24, 12
metrics = {'revenue': ('importe_total', 'sum'), 'clients': ('id_cliente', 'nunique')}

def holt_winters(serie):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return ExponentialSmoothing(serie, trend='add', seasonal='add', seasonal_periods=12).fit()

def series(c, column, how):
    s = c.groupby(c.fecha_llegada.dt.to_period('M').dt.to_timestamp())[column].agg(how)
    serie = s.reindex(months, fill_value=0).astype(float)
    serie.index.freq = 'MS'
    train, test = serie[:-TEST], serie[-TEST:]
    fitted = np.maximum(0, holt_winters(train).forecast(TEST))
    baseline = serie.shift(12)[-TEST:]
    future = np.maximum(0, holt_winters(serie).forecast(HORIZON))
    # La referencia estacional (mismo mes del año anterior) permite juzgar si el modelo aporta algo.
    return {'mae': float(np.mean(np.abs(test - fitted))), 'baseline_mae': float(np.mean(np.abs(test - baseline))),
            'history': [{'month': d.strftime('%Y-%m'), 'value': round(float(v), 2)} for d, v in serie.items()],
            'test': [{'month': d.strftime('%Y-%m'), 'value': round(float(v), 2)} for d, v in fitted.items()],
            'future': [{'month': d.strftime('%Y-%m'), 'value': round(float(v), 2)} for d, v in future.items()]}

hotels = ['Todos'] + sorted(df.hotel.unique().tolist())
result = {'model': 'Holt-Winters aditivo (tendencia y estacionalidad de 12 meses)', 'horizon': HORIZON, 'test_months': TEST,
          'test_start': months[-TEST].strftime('%Y-%m'), 'test_end': months[-1].strftime('%Y-%m'),
          'series': {h: {k: series(completed if h == 'Todos' else completed[completed.hotel.eq(h)], *v) for k, v in metrics.items()} for h in hotels}}
(ROOT / 'dist/prevision.json').write_text(json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(',', ':')), encoding='utf8')
print(json.dumps({h: {k: {'mae': round(v['mae'], 1), 'baseline_mae': round(v['baseline_mae'], 1)} for k, v in m.items()} for h, m in result['series'].items()}, ensure_ascii=False, indent=2))
