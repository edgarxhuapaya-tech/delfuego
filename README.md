# Del fuego a tu mesa

Recetario peruano con presupuesto, lista de compras con cantidades reales y **envío al carrito de Plaza Vea** con verificación de stock en vivo por distrito.

- `index.html` — la app (recetas embebidas).
- `server.py` — sirve la app y expone `/api/pvcart`, que consulta el stock real de Plaza Vea (por coordenadas del distrito) y arma el carrito solo con productos disponibles, reemplazando los agotados.
- `hero.jpg` — foto de portada.

## Correr local
```
python3 server.py
# http://localhost:8787
```

## Deploy en Render
Servicio web Python (free). Start command: `python server.py`. Render asigna `$PORT` automáticamente. Config en `render.yaml`.

Trabajo realizado por Edgar Huapaya.
