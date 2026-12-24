# Watchdog: aviso cuando una automatización no corrió

`.github/workflows/watchdog.yml` + `core/watchdog.py` (reglas) + `core/watchdog_run.py` (API y Telegram).

## Qué mira

| Workflow | Máximo sin éxito real | Redisparo posible |
|---|---|---|
| `type-beats-daily` | 34 h | sí |
| `kit-weekly` | 34 h | no (una corrida manual hace un solo canal) |
| `wyrescapes-daily` | 30 h | sí |
| `ambrnoir-daily` | 30 h | sí |
| `melodic-saint-daily` | 34 h | sí |
| `alabama-daily` | 34 h | sí |
| `darktrap-daily` | 34 h | sí |

Corrida real: por horario (en WyreScapes y ambrnoir, también el respaldo `workflow_run`) o manual marcada `[live]`
en su nombre. Simulaciones, pilotos, verificaciones y corridas de un solo canal no cuentan. Beats y Loops
usan 34 h porque sus crons llegan hasta ~12 h tarde.

## Aviso

Telegram (`AUTOMATION_TELEGRAM_*`; si faltan, `KIT_TELEGRAM_*`). Cada aviso queda en un issue
`Watchdog: <workflow> sin corrida real`: no se repite antes de 12 h y se cierra solo al recuperarse.
Un workflow desactivado a mano no se vigila.

## Redisparo automático (apagado)

Activar:

```
gh variable set WATCHDOG_DISPATCH --body true
```

Apagar: la misma orden con `--body false`. Redispara solo si no arrancó ninguna corrida real a tiempo
(una que falló no se repite), sin otra en curso y como mucho una vez cada 20 h. El cupo de 25 subidas
diarias lo sigue aplicando el worker (`core/upload_budget.py`); WyreScapes no usa ese cupo y saltea los
días ya subidos.

## Prueba

```
gh workflow run watchdog.yml -f test_message=true
```

Manda un mensaje de ejemplo y solo lee el estado. Con `test_message=false` revisa de verdad.

## Límite

La vigilancia también corre en GitHub Actions: si GitHub no dispara ningún evento (ni sus crons ni
las corridas vigiladas), no puede avisar. Para cubrir eso hace falta un disparador externo.
