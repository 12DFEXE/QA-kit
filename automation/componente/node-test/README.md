# componente/node-test

Test de componente con `node:test` (incluido en Node 22+, sin dependencias) sobre la [demo-app](../../soporte/demo-app/) real.

```bash
npm test     # deja reports/junit.xml
```

- `app.js` dice qué componente se prueba: en tu proyecto, el módulo que arma tu app sin abrir un puerto (el `app` de Express o Fastify).
- `test/doubles.js` tiene los dobles de las dependencias: acá, un store que funciona como el real y además registra lo que se guardó.
- El test levanta la app en un puerto libre de `127.0.0.1`, con un usuario y una clave generados en el momento, y la cierra al terminar.

Escenario: `@US1-S06` (ver [component](../README.md)). Estado: funcional.
