'use strict';
// Dobles de las dependencias del servicio. En tu proyecto: lo que el servicio recibe por inyección
// (repositorio, cliente de otro servicio, reloj) se reemplaza acá, nunca la lógica que se prueba.
const { memoryStore } = require('../app');

/** Store que funciona como el real y además registra lo que se guardó. */
function spyStore() {
  const real = memoryStore();
  const added = [];
  return { ...real, added, add: (data) => { added.push(data); return real.add(data); } };
}

module.exports = { spyStore };
