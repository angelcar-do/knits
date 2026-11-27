"use strict";

const CLAVE_CARRITO = "customKnitsCarrito";

const PRECIOS = {
    "monedero tejido": 45000,
    "vestido tejido": 200000,
    "gorro tejido": 25000,
    "mochila tejida": 125000
};

const IMAGENES = {
    "monedero tejido": "img/Monedero.jpg",
    "vestido tejido": "img/Vestido.jpg",
    "gorro tejido": "img/Gorro.jpg",
    "mochila tejida": "img/Mochila.jpg"
};

let carrito = cargarCarrito();

function cargarCarrito() {
    try {
        const datos = JSON.parse(localStorage.getItem(CLAVE_CARRITO) || "[]");
        if (!Array.isArray(datos)) return [];

        return datos.filter(p =>
            p &&
            typeof p.nombre === "string" &&
            Number.isFinite(p.precio) &&
            Number.isInteger(p.cantidad) &&
            p.cantidad > 0
        );
    } catch (error) {
        return [];
    }
}

function guardarCarrito() {
    try {
        localStorage.setItem(CLAVE_CARRITO, JSON.stringify(carrito));
    } catch (error) {
        console.warn("No se pudo guardar el carrito.", error);
    }
}

function formatoPrecio(valor) {
    return new Intl.NumberFormat("es-CO", {
        style: "currency",
        currency: "COP",
        maximumFractionDigits: 0
    }).format(valor);
}

let tokenCsrf = "";

async function haySesion() {
    try {
        const respuesta = await fetch(
            "backend/usuarios/estado_sesion.php",
            {
                credentials: "same-origin",
                cache: "no-store"
            }
        );

        if (!respuesta.ok) {
            return false;
        }

        const datos = await respuesta.json();

        tokenCsrf = datos.csrf_token || "";

        return datos.logueado === true;

    } catch (error) {
        console.error("Error verificando la sesión:", error);
        return false;
    }
}

function actualizarContador() {
    const contador = document.getElementById("contador");

    if (contador) {
        contador.textContent = carrito.reduce(
            (total, producto) => total + producto.cantidad,
            0
        );
    }
}

function agregarCarrito(producto, precio) {
    if (typeof producto !== "string" || !producto.trim()) {
        alert("No se pudo identificar el producto.");
        return;
    }

    const nombre = producto.trim();
    const clave = nombre.toLowerCase();

    const precioFinal = precio === undefined
        ? PRECIOS[clave]
        : Number(precio);

    if (!Number.isFinite(precioFinal) || precioFinal < 0) {
        alert("No se encontró un precio válido para " + nombre + ".");
        return;
    }

    const existente = carrito.find(
        p => p.nombre.toLowerCase() === clave
    );

    if (existente) {
        existente.cantidad++;
    } else {
        carrito.push({
            nombre: nombre,
            precio: precioFinal,
            cantidad: 1
        });
    }

    guardarCarrito();
    actualizarContador();

    mostrarAviso(nombre + " agregado al carrito");
}

function mostrarAviso(texto) {
    let aviso = document.getElementById("avisoCarrito");

    if (!aviso) {
        aviso = document.createElement("div");
        aviso.id = "avisoCarrito";

        Object.assign(aviso.style, {
            position: "fixed",
            bottom: "24px",
            right: "24px",
            zIndex: "10001",
            background: "#694b45",
            color: "#fff",
            padding: "14px 22px",
            borderRadius: "10px",
            boxShadow: "0 4px 16px #0003",
            fontSize: "14px",
            maxWidth: "calc(100% - 48px)"
        });

        document.body.appendChild(aviso);
    }

    aviso.textContent = "✓ " + texto;
    aviso.style.display = "block";

    clearTimeout(aviso._temporizador);
    aviso._temporizador = setTimeout(() => {
        aviso.style.display = "none";
    }, 2200);
}


function crearVentanaCarrito() {
    if (document.getElementById("ventanaCarrito")) return;

    const ventana = document.createElement("div");
    ventana.id = "ventanaCarrito";

    ventana.innerHTML = `
        <div class="carrito-panel"
             role="dialog"
             aria-modal="true"
             aria-labelledby="tituloCarrito">

            <div class="carrito-encabezado">
                <h2 id="tituloCarrito" class="carrito-titulo">
                    <span class="carrito-icono-titulo">
                        <i class="fa-solid fa-cart-shopping"></i>
                    </span>
                    Tu carrito
                </h2>

                <button id="cerrarCarrito"
                        type="button"
                        aria-label="Cerrar carrito">
                    &times;
                </button>
            </div>

            <div id="listaCarrito"></div>

            <div class="carrito-resumen">
                <div class="carrito-resumen-linea">
                    <span>Resumen de tu compra</span>
                    <i class="fa-solid fa-receipt"></i>
                </div>
                <div id="totalCarrito">Total: $0</div>
            </div>

            <div class="carrito-acciones">
                <button id="vaciarCarrito"
                        class="carrito-boton carrito-boton-vaciar"
                        type="button">
                    <i class="fa-regular fa-trash-can"></i>
                    Vaciar carrito
                </button>

                <button id="seguirComprando"
                        class="carrito-boton carrito-boton-seguir"
                        type="button">
                    Seguir comprando
                    <i class="fa-solid fa-arrow-right"></i>
                </button>

                <button id="finalizarCompra"
                        class="carrito-boton carrito-boton-seguir"
                        type="button">
                    Finalizar compra
                    <i class="fa-solid fa-credit-card"></i>
                </button>
            </div>
        </div>
    `;

    document.body.appendChild(ventana);

    document.getElementById("cerrarCarrito").addEventListener(
        "click", cerrarVentanaCarrito
    );

    document.getElementById("seguirComprando").addEventListener(
        "click", cerrarVentanaCarrito
    );


    document.getElementById("finalizarCompra")
        .addEventListener("click", async () => {
            if (carrito.length === 0) {
                alert("Tu carrito está vacío.");
                return;
            }

            if (await haySesion()) {
                window.location.href = "finalizar-compra.php";
            } else {
                const irALogin = confirm(
                    "Inicia sesión para finalizar tu compra. " +
                    "Tu carrito se conservará.\n\n" +
                    "¿Quieres ir a iniciar sesión ahora?"
                );

                if (irALogin) {
                    window.location.href = "login.php?redirect=finalizar-compra.php";
                }
            }
        });

    ventana.addEventListener("click", evento => {
        if (evento.target === ventana) {
            cerrarVentanaCarrito();
        }
    });

    document.getElementById("vaciarCarrito").addEventListener("click", () => {
        if (carrito.length === 0) {
            alert("Tu carrito ya está vacío.");
            return;
        }

        if (confirm("¿Seguro que deseas vaciar el carrito?")) {
            carrito = [];
            guardarCarrito();
            actualizarContador();
            renderizarCarrito();
        }
    });

    document.getElementById("listaCarrito").addEventListener(
        "click", evento => {
            const boton = evento.target.closest("button[data-accion]");
            if (!boton) return;

            const indice = Number(boton.dataset.indice);
            const producto = carrito[indice];

            if (!producto) return;

            if (boton.dataset.accion === "sumar") {
                producto.cantidad++;
            } else if (boton.dataset.accion === "restar") {
                producto.cantidad--;

                if (producto.cantidad <= 0) {
                    carrito.splice(indice, 1);
                }
            } else if (boton.dataset.accion === "eliminar") {
                carrito.splice(indice, 1);
            }

            guardarCarrito();
            actualizarContador();
            renderizarCarrito();
        }
    );
}


function cerrarVentanaCarrito() {
    const ventana = document.getElementById("ventanaCarrito");
    if (ventana) ventana.style.display = "none";
}

function abrirCarrito() {
    crearVentanaCarrito();
    renderizarCarrito();

    document.getElementById("ventanaCarrito").style.display = "flex";
}


function renderizarCarrito() {
    const lista = document.getElementById("listaCarrito");
    const totalElemento = document.getElementById("totalCarrito");

    if (!lista || !totalElemento) return;

    if (carrito.length === 0) {
        lista.innerHTML = `
            <div class="carrito-vacio">
                <i class="fa-solid fa-bag-shopping"></i>
                <strong>Tu carrito está vacío</strong>
                ¡Agrega tus tejidos favoritos y vuelve aquí!
            </div>
        `;

        totalElemento.textContent = "Total: " + formatoPrecio(0);
        return;
    }

    lista.replaceChildren();

    carrito.forEach((producto, indice) => {
        const fila = document.createElement("div");
        fila.className = "carrito-producto";

        const informacion = document.createElement("div");
        informacion.className = "carrito-producto-info";

        const detalle = document.createElement("div");
        detalle.className = "carrito-producto-detalle";


        const rutaImagen = IMAGENES[producto.nombre.trim().toLowerCase()];

        if (rutaImagen) {
            const imagen = document.createElement("img");
            imagen.className = "carrito-producto-imagen";
            imagen.src = rutaImagen;
            imagen.alt = producto.nombre;
            detalle.appendChild(imagen);
        }

        const nombre = document.createElement("strong");
        nombre.className = "carrito-producto-nombre";
        nombre.textContent = producto.nombre;

        const precio = document.createElement("p");
        precio.className = "carrito-producto-precio";
        precio.textContent = formatoPrecio(producto.precio) + " por unidad";

        const subtotal = document.createElement("p");
        subtotal.className = "carrito-producto-subtotal";
        subtotal.textContent =
            "Subtotal: " + formatoPrecio(producto.precio * producto.cantidad);

        informacion.append(nombre, precio, subtotal);
        detalle.appendChild(informacion);

        const controles = document.createElement("div");
        controles.className = "carrito-producto-controles";

        const cantidad = document.createElement("div");
        cantidad.className = "carrito-cantidad";

        const botonRestar = document.createElement("button");
        botonRestar.type = "button";
        botonRestar.textContent = "−";
        botonRestar.dataset.accion = "restar";
        botonRestar.dataset.indice = indice;
        botonRestar.setAttribute("aria-label", "Disminuir cantidad");

        const numeroCantidad = document.createElement("span");
        numeroCantidad.textContent = producto.cantidad;

        const botonSumar = document.createElement("button");
        botonSumar.type = "button";
        botonSumar.textContent = "+";
        botonSumar.dataset.accion = "sumar";
        botonSumar.dataset.indice = indice;
        botonSumar.setAttribute("aria-label", "Aumentar cantidad");

        cantidad.append(botonRestar, numeroCantidad, botonSumar);

        const botonEliminar = document.createElement("button");
        botonEliminar.type = "button";
        botonEliminar.className = "carrito-eliminar";
        botonEliminar.dataset.accion = "eliminar";
        botonEliminar.dataset.indice = indice;
        botonEliminar.innerHTML =
            '<i class="fa-regular fa-trash-can"></i> Eliminar';

        controles.append(cantidad, botonEliminar);
        fila.append(detalle, controles);
        lista.appendChild(fila);
    });

    const total = carrito.reduce(
        (suma, producto) => suma + producto.precio * producto.cantidad,
        0
    );

    totalElemento.textContent = "Total: " + formatoPrecio(total);
}


function obtenerCarrito() {
    return carrito.map(producto => ({ ...producto }));
}

function calcularTotalCarrito() {
    return carrito.reduce(
        (total, producto) => total + producto.precio * producto.cantidad,
        0
    );
}

function vaciarCarrito() {
    carrito = [];
    guardarCarrito();
    actualizarContador();
    renderizarCarrito();
}

function verProductos() {
    const productos = document.getElementById("productos");

    if (productos) {
        productos.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
    }
}

function solicitarPersonalizado() {
    alert(
        "¡Gracias por tu interés en Custom Knits! " +
        "Próximamente podrás solicitar tus prendas personalizadas."
    );
}

document.addEventListener("DOMContentLoaded", () => {
    actualizarContador();

    const slides = document.querySelectorAll(
        ".hero-imagen .hero-slide"
    );

    if (slides.length === 0) return;

    let actual = 0;
    let temporizador = null;

    const DURACION_IMAGEN = 5000;

    function limpiarTemporizador() {
        if (temporizador !== null) {
            clearTimeout(temporizador);
            temporizador = null;
        }
    }

    function mostrarSlide(indice) {
        limpiarTemporizador();
        slides.forEach(slide => {
            slide.classList.remove("activo");

            if (slide.tagName === "VIDEO") {
                slide.pause();
                slide.onended = null;
                slide.onerror = null;
            }
        });

        actual = indice;
        const slideActual = slides[actual];

        slideActual.classList.add("activo");


        if (slideActual.tagName !== "VIDEO") {
            temporizador = setTimeout(() => {
                siguienteSlide();
            }, DURACION_IMAGEN);

            return;
        }

        slideActual.muted = true;
        slideActual.playsInline = true;
        slideActual.currentTime = 0;

        slideActual.onended = () => {
            siguienteSlide();
        };

        slideActual.onerror = () => {
            console.error(
                "No se pudo cargar el video:",
                slideActual.querySelector("source")?.src
            );

            siguienteSlide();
        };

        const reproduccion = slideActual.play();

        if (reproduccion !== undefined) {
            reproduccion.catch(error => {
                console.error(
                    "No se pudo reproducir el video:",
                    error
                );

                if (slideActual.classList.contains("activo")) {
                    temporizador = setTimeout(() => {
                        siguienteSlide();
                    }, DURACION_IMAGEN);
                }
            });
        }
    }

    function siguienteSlide() {
        const siguiente = (actual + 1) % slides.length;
        mostrarSlide(siguiente);
    }

    mostrarSlide(0);
});

async function cargarProductosDesdeMongoDB() {
    const contenedor = document.getElementById("productosGrid");

    if (!contenedor) return;

    try {
        const respuesta = await fetch("backend/productos/listar.php");

        if (!respuesta.ok) {
            throw new Error("No se pudieron consultar los productos.");
        }

        const datos = await respuesta.json();

        if (!datos.ok || !Array.isArray(datos.productos)) {
            throw new Error("La respuesta del catálogo no es válida.");
        }

        if (datos.productos.length === 0) {
            contenedor.textContent = "Todavía no hay productos disponibles.";
            return;
        }

        contenedor.replaceChildren();

        datos.productos.forEach(producto => {
            const tarjeta = document.createElement("article");
            tarjeta.className = "producto";
            tarjeta.tabIndex = 0;
            tarjeta.setAttribute("role", "link");
            tarjeta.setAttribute("aria-label", "Ver detalles de " + producto.nombre);

            const abrirDetalle = () => {
                try {
                    localStorage.setItem(
                        "customKnitsProductoDetalle",
                        JSON.stringify(producto)
                    );
                    window.location.href = "detalle-producto.php";
                } catch (error) {
                    console.error("No se pudo abrir el detalle del producto:", error);
                    alert("No se pudo abrir el detalle de este producto.");
                }
            };

            tarjeta.addEventListener("click", evento => {
                if (evento.target.closest("button")) return;
                abrirDetalle();
            });

            tarjeta.addEventListener("keydown", evento => {
                if (evento.key === "Enter" || evento.key === " ") {
                    if (evento.target === tarjeta) {
                        evento.preventDefault();
                        abrirDetalle();
                    }
                }
            });

            const imagenContenedor = document.createElement("div");
            imagenContenedor.className = "imagen-producto";

            const imagen = document.createElement("img");
            imagen.src = producto.imagen;
            imagen.alt = producto.nombre;

            const favorito = document.createElement("button");
            favorito.className = "favorito";
            favorito.type = "button";
            favorito.setAttribute("aria-label", "Marcar como favorito");

            const corazon = document.createElement("i");
            corazon.className = "fa-regular fa-heart";
            favorito.appendChild(corazon);

            imagenContenedor.append(imagen, favorito);

            const informacion = document.createElement("div");
            informacion.className = "info-producto";

            const nombre = document.createElement("h3");
            nombre.textContent = producto.nombre;

            const precio = document.createElement("p");
            precio.className = "precio";
            precio.textContent = formatoPrecio(Number(producto.precio));

            const boton = document.createElement("button");
            boton.type = "button";
            boton.innerHTML =
                '<i class="fa-solid fa-cart-shopping"></i> Agregar al carrito';

            boton.addEventListener("click", () => {
                agregarCarrito(producto.nombre, Number(producto.precio));
            });

            informacion.append(nombre, precio, boton);
            tarjeta.append(imagenContenedor, informacion);
            contenedor.appendChild(tarjeta);
        });

    } catch (error) {
        console.error("Error cargando el catálogo:", error);
        contenedor.textContent =
            "No pudimos cargar los productos. Recarga la página para intentarlo de nuevo.";
    }
}

document.addEventListener("DOMContentLoaded", cargarProductosDesdeMongoDB);


/* ==========================================
   MENÚ HAMBURGUESA — CUSTOM KNITS
   ========================================== */

const menuToggle = document.getElementById("menuToggle");
const menuPrincipal = document.getElementById("menuPrincipal");
const menuFondo = document.getElementById("menuFondo");

if (menuToggle && menuPrincipal) {

    const iconoMenu = menuToggle.querySelector("i");
    let ultimoElementoEnfocado = null;

    const estaEnMovil = () => window.innerWidth <= 1100;

    function actualizarIcono(abierto) {
        if (iconoMenu) {
            iconoMenu.className = abierto
                ? "fa-solid fa-xmark"
                : "fa-solid fa-bars";
        }

        menuToggle.setAttribute(
            "aria-label",
            abierto ? "Cerrar menú" : "Abrir menú"
        );

        menuToggle.setAttribute(
            "aria-expanded",
            String(abierto)
        );
    }

    function abrirMenu() {
        if (!estaEnMovil()) return;

        ultimoElementoEnfocado = document.activeElement;

        menuPrincipal.classList.add("abierto");
        document.body.classList.add("menu-abierto");

        actualizarIcono(true);

        if (menuFondo) {
            menuFondo.setAttribute("aria-hidden", "false");
        }

        const primerEnlace = menuPrincipal.querySelector("a");

        if (primerEnlace) {
            primerEnlace.focus();
        }
    }

    function cerrarMenu() {
        menuPrincipal.classList.remove("abierto");
        document.body.classList.remove("menu-abierto");

        actualizarIcono(false);

        if (menuFondo) {
            menuFondo.setAttribute("aria-hidden", "true");
        }

        if (
            ultimoElementoEnfocado &&
            typeof ultimoElementoEnfocado.focus === "function"
        ) {
            ultimoElementoEnfocado.focus();
        }
    }

    menuToggle.addEventListener("click", () => {
        const abierto = menuPrincipal.classList.contains("abierto");

        if (abierto) {
            cerrarMenu();
        } else {
            abrirMenu();
        }
    });

    // Cerrar al seleccionar una opción
    menuPrincipal.querySelectorAll("a").forEach(enlace => {
        enlace.addEventListener("click", () => {
            if (estaEnMovil()) {
                cerrarMenu();
            }
        });
    });

    // Cerrar al tocar el fondo
    if (menuFondo) {
        menuFondo.addEventListener("click", cerrarMenu);
    }

    // Cerrar con Escape
    document.addEventListener("keydown", evento => {
        if (
            evento.key === "Escape" &&
            menuPrincipal.classList.contains("abierto")
        ) {
            cerrarMenu();
            menuToggle.focus();
        }
    });

    // Cerrar al volver a escritorio
    window.addEventListener("resize", () => {
        if (!estaEnMovil()) {
            cerrarMenu();
        }
    });

    // Estado inicial
    actualizarIcono(false);

    if (menuFondo) {
        menuFondo.setAttribute("aria-hidden", "true");
    }
}
