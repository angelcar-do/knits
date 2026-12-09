<?php
declare(strict_types=1);

require_once __DIR__ . '/backend/config/sesion.php';
require_once __DIR__ . '/backend/config/csrf.php';

if (!isset($_SESSION['usuario']) || !is_array($_SESSION['usuario'])) {
    header('Location: login.php');
    exit;
}

$csrfToken = obtenerTokenCsrf();

$rolUsuario = $_SESSION['rol']
    ?? ($_SESSION['usuario']['rol'] ?? 'cliente');

$esAdministrador = $rolUsuario === 'admin';
?>
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Custom Knits</title>

    <meta name="csrf-token" content="<?= htmlspecialchars($csrfToken, ENT_QUOTES, 'UTF-8') ?>">

    <link rel="stylesheet" href="frontend/css/estil.css">
    <link rel="stylesheet"
          href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">

    <style>
        .btn-admin {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            padding: 10px 14px;
            background: #222;
            color: #fff !important;
            border-radius: 8px;
            text-decoration: none;
            font-weight: 600;
            transition: background .2s ease;
        }

        .btn-admin:hover {
            background: #444;
        }
    </style>
</head>

<body>

<header class="header">

    <div class="logo">
        <img src="img/logo.jpg" alt="Logo Custom Knits">
        <div>
            <h1>Custom Knits</h1>
            <span>TEJIDOS CON AMOR</span>
        </div>
    </div>

    <nav class="menu">
        <a href="#inicio" class="activo">Inicio</a>
        <a href="#productos">Productos</a>
        <a href="#personalizados">Personalizados</a>
        <a href="#nosotros">Sobre nosotros</a>
        <a href="#contacto">Contacto</a>
        <a href="mis-pedidos.php">Mis pedidos</a>

        <?php if ($esAdministrador): ?>
            <a href="admin.php" class="btn-admin">
                <i class="fa-solid fa-gauge-high"></i>
                Panel de administrador
            </a>
        <?php endif; ?>
    </nav>

    <a href="backend/usuarios/logout.php">Cerrar sesión</a>

    <div class="iconos">
        <i class="fa-solid fa-magnifying-glass"></i>
        <i class="fa-regular fa-user"></i>

        <div class="carrito"
             onclick="abrirCarrito()"
             role="button"
             tabindex="0"
             onkeydown="if(event.key==='Enter'||event.key===' '){event.preventDefault();abrirCarrito();}">
            <i class="fa-solid fa-cart-shopping"></i>
            <span id="contador">0</span>
        </div>
    </div>

</header>

<section class="hero" id="inicio">
    <div class="hero-texto">
        <p class="bienvenida">BIENVENIDO A CUSTOM KNITS</p>

        <h2>Prendas tejidas a mano<br>que cuentan historias</h2>

        <p>
            Descubre nuestra colección de prendas y accesorios tejidos
            con amor, diseñados para brindarte comodidad, estilo y un
            toque único.
        </p>

        <button onclick="verProductos()">
            Ver productos
            <i class="fa-solid fa-arrow-right"></i>
        </button>
    </div>

    <div class="hero-imagen">
        <img class="hero-slide activo"
             src="img/tejido.jpg"
             alt="Prendas tejidas a mano">

        <img class="hero-slide"
             src="img/gorro.jpg"
             alt="Tejidos personalizados">

        <video class="hero-slide" muted playsinline preload="auto">
            <source src="img/vdtejido.mp4" type="video/mp4">
        </video>
    </div>
</section>

<section class="categorias">
    <div class="categoria">
        <i class="fa-solid fa-shirt"></i>
        <p>Suéteres</p>
    </div>

    <div class="categoria">
        <i class="fa-solid fa-hat-cowboy"></i>
        <p>Gorros</p>
    </div>

    <div class="categoria">
        <i class="fa-solid fa-mitten"></i>
        <p>Bufandas</p>
    </div>

    <div class="categoria">
        <i class="fa-solid fa-bag-shopping"></i>
        <p>Bolsos</p>
    </div>

    <div class="categoria">
        <i class="fa-solid fa-child-reaching"></i>
        <p>Ropa para bebé</p>
    </div>

    <div class="categoria">
        <i class="fa-solid fa-gift"></i>
        <p>Personalizados</p>
    </div>
</section>

<section class="productos" id="productos">
    <div class="titulo-seccion">
        <span></span>
        <h2>Productos destacados</h2>
        <span></span>
    </div>

    <p class="subtitulo">Diseños únicos, hechos para ti</p>

    <div class="productos-grid" id="productosGrid">
        <p>Cargando productos...</p>

        <article class="producto">
            <div class="imagen-producto">
                <img src="img/monedero.jpg" alt="Monedero tejido">
                <button class="favorito">
                    <i class="fa-regular fa-heart"></i>
                </button>
            </div>

            <div class="info-producto">
                <h3>Monedero tejido</h3>
                <p class="precio">$45.000</p>

                <button onclick="agregarCarrito('monedero tejido')">
                    <i class="fa-solid fa-cart-shopping"></i>
                    Agregar al carrito
                </button>
            </div>
        </article>

        <article class="producto">
            <div class="imagen-producto">
                <img src="img/vestido.jpg" alt="Vestido tejido">
                <button class="favorito">
                    <i class="fa-regular fa-heart"></i>
                </button>
            </div>

            <div class="info-producto">
                <h3>Vestido tejido</h3>
                <p class="precio">$200.000</p>

                <button onclick="agregarCarrito('Vestido tejido')">
                    <i class="fa-solid fa-cart-shopping"></i>
                    Agregar al carrito
                </button>
            </div>
        </article>
    </div>
</section>


<section class="personalizacion" id="personalizados">

    <!-- Video de fondo -->
    <video class="personalizacion-video"
           autoplay
           muted
           loop
           playsinline
           preload="metadata">
        <source src="img/vdtejido.jpg" type="video/mp4">
        Tu navegador no admite videos.
    </video>

    <!-- Capa oscura -->
    <div class="personalizacion-overlay"></div>

    <!-- Contenido centrado -->
    <div class="personalizacion-texto">

        <p class="personalizacion-etiqueta">HAZLO ÚNICO</p>

        <h2>Personaliza tu pedido</h2>

        <p>
            Elige colores, diseños y tallas.
            Creamos la prenda perfecta según tus gustos y necesidades.
        </p>

        <button onclick="solicitarPersonalizado()">
            Solicitar personalizado
            <i class="fa-solid fa-arrow-right"></i>
        </button>

    </div>

</section>

<section class="sobre-nosotros" id="nosotros">
    <div class="titulo-seccion">
        <span></span>
        <h2>Sobre nosotros</h2>
        <span></span>
    </div>

    <p>
        En Custom Knits tejemos cada prenda a mano, con cariño y atención
        al detalle. Desde Cartagena creamos piezas únicas, pensadas para
        ti y hechas a tu medida.
    </p>
</section>

<footer id="contacto">
    <div class="footer-contenido">

        <div class="footer-logo">
            <img src="img/logo.jpg" alt="Logo Custom Knits">
            <h2>Custom Knits</h2>
            <p>TEJIDOS CON AMOR</p>
        </div>

        <div>
            <h3>Enlaces rápidos</h3>
            <a href="#inicio">Inicio</a>
            <a href="#productos">Productos</a>
            <a href="#personalizados">Personalizados</a>
            <a href="#contacto">Contacto</a>
        </div>

        <div>
            <h3>Contáctanos</h3>
            <p>customknits@gmail.com</p>
            <p>+57 3019577903</p>
            <p>Cartagena, Bolívar</p>
        </div>

        <div>
            <h3>Suscríbete</h3>
            <p>Recibe nuestras novedades y ofertas especiales.</p>

            <div class="suscripcion">
                <input type="email" placeholder="Tu correo electrónico">
                <button>Suscribirme</button>
            </div>
        </div>
    </div>

    <div class="footer-final">
        <p>© 2026 Custom Knits. Todos los derechos reservados.</p>
    </div>
</footer>

<script src="frontend/js/script.js"></script>

</body>
</html>
