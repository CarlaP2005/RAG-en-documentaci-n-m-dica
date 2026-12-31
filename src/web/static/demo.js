const formulario = document.querySelector("#formulario");
const campo = document.querySelector("#pregunta");
const resultado = document.querySelector("#resultado");
const botones = document.querySelectorAll("form button, .ejemplo");

// Todo el texto se añade con textContent: nada de lo que llegue se interpreta como HTML.
function crear(etiqueta, clase, texto) {
  const elemento = document.createElement(etiqueta);
  if (clase) elemento.className = clase;
  if (texto) elemento.textContent = texto;
  return elemento;
}

// Evita que "10" y "mg" queden en líneas distintas.
const unirUnidades = (texto) => texto.replace(/(\d) (?=mg|ml|g|kg|mcg|µg|%|°C)/g, "$1\u00a0");

function crearFuente(f) {
  const caja = crear("article", "fuente");
  const detalles = crear("details");
  detalles.append(crear("summary", "", "Leer el fragmento"), crear("div", "texto", f.texto));
  const enlace = crear("a", "", "Abrir la sección en CIMA");
  enlace.href = f.url;
  enlace.target = "_blank";
  enlace.rel = "noopener";
  caja.append(crear("h3", "", f.medicamento), crear("p", "", `${f.seccion} ${f.titulo}`), detalles, enlace);
  return caja;
}

function mostrarEspera(pregunta) {
  const espera = crear("div", "espera");
  const pastillas = crear("div", "pastillas");
  pastillas.append(crear("i"), crear("i"), crear("i"));
  espera.append(pastillas, crear("p", "", "Buscando en las fichas y redactando la respuesta. Suele tardar unos 10 segundos."));
  resultado.replaceChildren(crear("p", "consulta", pregunta), espera);
  resultado.hidden = false;
}

function mostrarRespuesta(pregunta, datos) {
  const partes = [crear("p", "consulta", pregunta)];
  let titulo = datos.fuentes.length === 1 ? "Fuente" : "Fuentes";
  if (datos.estado === "sin_modelo") {
    partes.push(crear("p", "respuesta", "Ahora mismo no puedo redactar la respuesta."));
    partes.push(crear("p", "nota", "Los modelos están saturados o han llegado a su límite. Estos son los fragmentos que mejor encajan con tu pregunta, pero puede que no la contesten."));
    titulo = "Fragmentos encontrados";
  } else {
    partes.push(crear("p", "respuesta", unirUnidades(datos.respuesta)));
    if (datos.estado === "sin_respaldo") {
      partes.push(crear("p", "nota", "No respondo cuando no encuentro respaldo en las fichas. Comprueba si el medicamento está en la lista de abajo o pregunta de otra forma."));
    }
  }
  if (datos.fuentes.length) {
    const fuentes = crear("div", "fuentes");
    fuentes.append(crear("h2", "", titulo), ...datos.fuentes.map(crearFuente));
    partes.push(fuentes);
  }
  if (datos.modelo) partes.push(crear("p", "nota", `Redactada por ${datos.modelo}. Comprueba siempre la fuente.`));
  resultado.replaceChildren(...partes);
}

async function preguntar(pregunta) {
  botones.forEach((b) => (b.disabled = true));
  mostrarEspera(pregunta);
  resultado.scrollIntoView({ block: "start" });
  try {
    const respuesta = await fetch("/api/preguntar", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pregunta }),
    });
    const datos = await respuesta.json();
    if (!respuesta.ok) throw new Error(datos.error);
    mostrarRespuesta(pregunta, datos);
  } catch (error) {
    // Los errores del navegador son TypeError o SyntaxError; los nuestros traen un texto claro.
    const propio = error.name === "Error" && error.message;
    const texto = propio || "No he podido conectar con la demo. Comprueba que sigue abierta en PowerShell y repite la pregunta.";
    resultado.replaceChildren(crear("p", "consulta", pregunta), crear("p", "respuesta", texto));
  } finally {
    botones.forEach((b) => (b.disabled = false));
  }
}

formulario.addEventListener("submit", (evento) => {
  evento.preventDefault();
  const pregunta = campo.value.trim();
  if (pregunta) preguntar(pregunta);
});

campo.addEventListener("keydown", (evento) => {
  if (evento.key === "Enter" && !evento.shiftKey && !evento.isComposing) {
    evento.preventDefault();
    if (!botones[0].disabled) formulario.requestSubmit();
  }
});

document.querySelectorAll(".ejemplo").forEach((boton) =>
  boton.addEventListener("click", () => {
    campo.value = boton.textContent;
    preguntar(boton.textContent);
  }),
);

const sinTildes = (texto) => texto.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
document.querySelector("#filtro").addEventListener("input", (evento) => {
  const filtro = sinTildes(evento.target.value.trim());
  let visibles = 0;
  document.querySelectorAll("#medicamentos li").forEach((li) => {
    li.hidden = !sinTildes(li.textContent).includes(filtro);
    if (!li.hidden) visibles += 1;
  });
  document.querySelector("#sin-coincidencias").hidden = visibles > 0;
});
