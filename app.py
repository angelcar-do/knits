from __future__ import annotations

import os, re, secrets, logging, math
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from uuid import uuid4

import bcrypt
from bson import ObjectId
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, session, redirect, url_for, send_from_directory, abort
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import DuplicateKeyError
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')

app = Flask(__name__, template_folder='templates')
app.config.update(
    SECRET_KEY=os.getenv('FLASK_SECRET_KEY') or secrets.token_hex(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE', 'false').lower() == 'true',
    MAX_CONTENT_LENGTH=6 * 1024 * 1024,
)
logging.basicConfig(level=logging.INFO)

_mongo = None
_db = None

def db():
    global _mongo, _db
    if _db is None:
        uri = os.getenv('MONGODB_URI', '').strip()
        database = os.getenv('MONGODB_DATABASE', '').strip()
        if not uri or not database:
            raise RuntimeError('Configura MONGODB_URI y MONGODB_DATABASE en el archivo .env')
        _mongo = MongoClient(uri, serverSelectionTimeoutMS=8000)
        _mongo.admin.command('ping')
        _db = _mongo[database]
        try:
            _db.usuarios.create_index([('correo', ASCENDING)], unique=True)
            _db.productos.create_index([('codigo', ASCENDING)], unique=True, sparse=True)
        except Exception:
            app.logger.exception('No se pudieron verificar los índices de MongoDB')
    return _db


def json_error(message, status=400):
    return jsonify(ok=False, mensaje=message), status


def json_body():
    return request.get_json(silent=True) or {}


def csrf_token():
    token = session.get('_csrf_token')
    if not token:
        token = secrets.token_urlsafe(32)
        session['_csrf_token'] = token
    return token


def check_csrf():
    sent = request.headers.get('X-CSRF-Token', '')
    expected = session.get('_csrf_token', '')
    return bool(sent and expected and secrets.compare_digest(sent, expected))


def require_csrf(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not check_csrf():
            return json_error('La sesión de seguridad ha caducado. Actualiza la página e inténtalo de nuevo.', 403)
        return fn(*args, **kwargs)
    return wrapped


def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = session.get('usuario')
        if not isinstance(user, dict) or not user.get('id'):
            if request.path.endswith('.php') and request.method == 'GET':
                return redirect('/login.php')
            return json_error('Debes iniciar sesión para continuar.', 401)
        return fn(*args, **kwargs)
    return wrapped


def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = session.get('usuario')
        if not isinstance(user, dict) or not user.get('id'):
            return json_error('Debes iniciar sesión para continuar.', 401)
        if user.get('rol') != 'admin':
            return json_error('No tienes permisos para acceder al panel.', 403)
        return fn(*args, **kwargs)
    return wrapped


def verify_legacy_php_password(password: str, stored_hash: str) -> bool:
    """Verifica hashes bcrypt creados por PHP password_hash(PASSWORD_DEFAULT)."""
    if not isinstance(stored_hash, str) or not stored_hash:
        return False
    try:
        encoded = stored_hash.encode('utf-8')
        # PHP suele guardar bcrypt como $2y$; bcrypt de Python usa $2b$.
        if encoded.startswith(b'$2y$'):
            encoded = b'$2b$' + encoded[4:]
        elif encoded.startswith(b'$2a$'):
            encoded = b'$2b$' + encoded[4:]
        if not encoded.startswith(b'$2b$'):
            app.logger.warning('Hash de usuario con formato no bcrypt; no se modificó.')
            return False
        return bcrypt.checkpw(password.encode('utf-8'), encoded)
    except (ValueError, TypeError, UnicodeError):
        app.logger.exception('No se pudo verificar el hash heredado de PHP')
        return False


def current_user():
    return session.get('usuario')

@app.context_processor
def inject_globals():
    return {'current_user': current_user(), 'csrf_token': csrf_token()}

@app.get('/')
@app.get('/index.php')
def home():
    return render_template('index.html')

@app.get('/login.php')
def login_page():
    return render_template('login.html')

@app.get('/registro.php')
def register_page():
    return render_template('registro.html')

@app.get('/admin.php')
@admin_required
def admin_page():
    return render_template('admin.html')

@app.get('/mis-pedidos.php')
@login_required
def my_orders_page():
    return render_template('mis-pedidos.html')

# Authentication endpoints: the .php paths are retained temporarily so existing JS keeps working.
@app.post('/backend/usuarios/registro.php')
def register():
    data = json_body()
    name = str(data.get('nombre', '')).strip()
    email = str(data.get('correo', '')).strip().lower()
    password = str(data.get('contrasena', ''))
    if not name or len(name) > 100 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email) or len(email) > 190 or len(password) < 8:
        return json_error('Revisa los datos ingresados.', 400)
    try:
        users = db().usuarios
        if users.find_one({'correo': email}):
            return json_error('Este correo ya está registrado.', 409)
        users.insert_one({'nombre': name, 'correo': email,
                          'contrasena_hash': bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
                          'rol': 'cliente', 'creado_en': datetime.now(timezone.utc)})
        return jsonify(ok=True, mensaje='Cuenta creada correctamente.'), 201
    except DuplicateKeyError:
        return json_error('Este correo ya está registrado.', 409)
    except Exception:
        app.logger.exception('Registro')
        return json_error('No se pudo crear la cuenta. Inténtalo más tarde.', 500)

@app.post('/backend/usuarios/login.php')
def login():
    data = json_body()
    email = str(data.get('correo', '')).strip().lower()
    password = str(data.get('contrasena', ''))
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email) or not password:
        return json_error('Correo o contraseña inválidos.', 400)
    try:
        user = db().usuarios.find_one({'correo': email})
        hashed = (user or {}).get('contrasena_hash', '')
        valid = False
        if user and hashed:
            valid = verify_legacy_php_password(password, hashed)
        if not valid:
            return json_error('Correo o contraseña incorrectos.', 401)
        session.clear()
        session['usuario'] = {'id': str(user['_id']), 'nombre': user.get('nombre', ''),
                              'correo': user.get('correo', ''), 'rol': user.get('rol', 'cliente')}
        csrf_token()
        return jsonify(ok=True, mensaje='Inicio de sesión correcto.')
    except Exception:
        app.logger.exception('Login')
        return json_error('No se pudo iniciar sesión. Inténtalo más tarde.', 500)

@app.get('/backend/usuarios/logout.php')
def logout():
    session.clear()
    return redirect('/login.php')

@app.get('/backend/usuarios/estado_sesion.php')
def session_status():
    user = current_user()
    return jsonify(ok=True, autenticado=bool(user), usuario=user, csrf_token=csrf_token())

# Public product catalogue.
@app.get('/backend/productos/listar.php')
def public_products():
    try:
        products = db().productos.find({'activo': True}, {'codigo':1,'nombre':1,'descripcion':1,'precio':1,'imagen':1,'categoria':1}).sort('nombre', ASCENDING)
        return jsonify(ok=True, productos=[{k: p.get(k, '' if k != 'precio' else 0) for k in ('codigo','nombre','descripcion','precio','imagen','categoria')} for p in products])
    except Exception:
        app.logger.exception('Listado público de productos')
        return json_error('No se pudieron consultar los productos.', 500)

@app.get('/backend/productos/admin_listar.php')
@admin_required
def admin_products():
    try:
        products = db().productos.find({}, {'codigo':1,'nombre':1,'descripcion':1,'precio':1,'imagen':1,'categoria':1,'activo':1}).sort('nombre', ASCENDING).limit(500)
        result=[]
        for p in products:
            result.append({'id':str(p['_id']), 'codigo':p.get('codigo',''), 'nombre':p.get('nombre',''),
                           'descripcion':p.get('descripcion',''), 'precio':float(p.get('precio',0)),
                           'imagen':p.get('imagen',''), 'categoria':p.get('categoria',''), 'activo':bool(p.get('activo',True))})
        return jsonify(ok=True, productos=result)
    except Exception:
        app.logger.exception('Admin listar productos')
        return json_error('No se pudieron consultar los productos.', 500)

@app.post('/backend/productos/guardar.php')
@admin_required
@require_csrf
def save_product():
    form=request.form
    product_id=form.get('id','').strip(); name=form.get('nombre','').strip(); desc=form.get('descripcion','').strip()
    category=form.get('categoria','').strip(); price=form.get('precio',''); active=form.get('activo','1')
    try: price=float(price)
    except (TypeError,ValueError): return json_error('El precio no es válido.',422)
    if not name or len(name)>100: return json_error('Escribe un nombre de hasta 100 caracteres.',422)
    if not category or len(category)>60: return json_error('Escribe una categoría de hasta 60 caracteres.',422)
    if len(desc)>1000 or not math.isfinite(price) or price<0 or price>1_000_000_000 or active not in ('0','1'):
        return json_error('Revisa los datos del producto.',422)
    try:
        collection=db().productos; existing=None
        if product_id:
            if not ObjectId.is_valid(product_id): return json_error('Identificador de producto no válido.',400)
            existing=collection.find_one({'_id':ObjectId(product_id)})
            if not existing: return json_error('El producto ya no existe.',404)
        image_path=(existing or {}).get('imagen','')
        upload=request.files.get('imagen')
        if upload and upload.filename:
            raw=upload.read(5*1024*1024+1); upload.stream.seek(0)
            if len(raw)>5*1024*1024: return json_error('La fotografía no puede superar 5 MB.',422)
            ext={'image/jpeg':'jpg','image/png':'png','image/webp':'webp'}.get(upload.mimetype)
            if not ext: return json_error('Formato no válido. Usa JPG, PNG o WEBP.',422)
            filename=f'{uuid4().hex}.{ext}'; folder=BASE_DIR/'uploads'/'productos'; folder.mkdir(parents=True,exist_ok=True)
            upload.save(folder/filename); image_path=f'uploads/productos/{filename}'
        elif not existing: return json_error('Selecciona una fotografía para el producto.',422)
        code=(existing or {}).get('codigo') or (re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')[:45] or 'producto')+'-'+secrets.token_hex(3)
        doc={'codigo':code,'nombre':name,'descripcion':desc,'precio':price,'imagen':image_path,'categoria':category,
             'activo':active=='1','actualizado_en':datetime.now(timezone.utc)}
        if existing:
            collection.update_one({'_id':existing['_id']},{'$set':doc}); return jsonify(ok=True,mensaje='Producto actualizado correctamente.')
        doc['creado_en']=datetime.now(timezone.utc); collection.insert_one(doc)
        return jsonify(ok=True,mensaje='Producto publicado correctamente.'),201
    except Exception:
        app.logger.exception('Guardar producto')
        return json_error('No se pudo guardar el producto.',500)

@app.post('/backend/productos/accion.php')
@admin_required
@require_csrf
def product_action():
    data=request.form; pid=data.get('id',''); action=data.get('accion','')
    if not ObjectId.is_valid(pid): return json_error('Identificador no válido.',400)
    active={'publicar':True,'ocultar':False,'eliminar':False}.get(action)
    if active is None: return json_error('Acción no válida.',400)
    try:
        result=db().productos.update_one({'_id':ObjectId(pid)},{'$set':{'activo':active,'actualizado_en':datetime.now(timezone.utc)}})
        if not result.matched_count: return json_error('Producto no encontrado.',404)
        msg='Producto publicado.' if action=='publicar' else ('Producto ocultado.' if action=='ocultar' else 'Producto retirado del catálogo.')
        return jsonify(ok=True,mensaje=msg)
    except Exception:
        app.logger.exception('Acción producto'); return json_error('No se pudo completar la acción.',500)

# Orders
@app.post('/backend/pedidos/crear.php')
@login_required
@require_csrf
def create_order():
    data=json_body(); items=data.get('productos')
    if not isinstance(items,list) or not 1<=len(items)<=50: return json_error('El carrito está vacío o no es válido.',400)
    try:
        collection=db().productos; order_items=[]; total=0
        for item in items:
            if not isinstance(item,dict): return json_error('Hay un producto inválido en el pedido.',400)
            code=item.get('codigo'); qty=item.get('cantidad')
            if not isinstance(code,str) or not re.fullmatch(r'[a-z0-9-]{1,80}',code) or not isinstance(qty,int) or not 1<=qty<=100:
                return json_error('Revisa los productos y las cantidades.',400)
            product=collection.find_one({'codigo':code,'activo':True})
            if not product: return json_error('Un producto ya no está disponible.',400)
            price=product.get('precio')
            if not isinstance(price,(int,float)) or not math.isfinite(price) or price<0 or int(price)!=price:
                return json_error('Hay un precio inválido en el catálogo.',500)
            subtotal=int(price)*qty; total+=subtotal
            order_items.append({'codigo':code,'nombre':str(product.get('nombre','')),'precio_unitario':int(price),'cantidad':qty,'subtotal':subtotal})
        if total<=0 or total>100_000_000_000: return json_error('El total del pedido no es válido.',400)
        result=db().pedidos.insert_one({'usuario_id':session['usuario']['id'],'productos':order_items,'total':total,'moneda':'COP','estado':'pendiente','creado_en':datetime.now(timezone.utc)})
        return jsonify(ok=True, mensaje='Pedido registrado correctamente.', pedido_id=str(result.inserted_id), total=total, moneda='COP'), 201
    except Exception:
        app.logger.exception('Crear pedido'); return json_error('No se pudo registrar el pedido.',500)

@app.get('/backend/pedidos/listar.php')
@login_required
def list_my_orders():
    try:
        docs=db().pedidos.find({'usuario_id':session['usuario']['id']}).sort('creado_en',DESCENDING).limit(100)
        orders=[]
        for p in docs:
            date=p.get('creado_en'); orders.append({'id':str(p['_id']),'fecha':date.strftime('%Y-%m-%d %H:%M:%S') if date else None,
                'productos':p.get('productos',[]),'total':p.get('total',0),'moneda':p.get('moneda','COP'),'estado':p.get('estado','pendiente')})
        return jsonify(ok=True,pedidos=orders)
    except Exception:
        app.logger.exception('Mis pedidos'); return json_error('No se pudieron consultar los pedidos.',500)

@app.get('/backend/pedidos/admin_listar.php')
@admin_required
def list_all_orders():
    try:
        docs=db().pedidos.find({}).sort('creado_en',DESCENDING).limit(200); result=[]
        for p in docs:
            date=p.get('creado_en'); result.append({'id':str(p['_id']),'usuario_id':str(p.get('usuario_id','')),'productos':p.get('productos',[]),
                'total':p.get('total',0),'moneda':p.get('moneda','COP'),'estado':p.get('estado','pendiente'),
                'creado_en':date.strftime('%Y-%m-%d %H:%M:%S') if date else None})
        return jsonify(ok=True,pedidos=result)
    except Exception:
        app.logger.exception('Admin pedidos'); return json_error('No se pudieron cargar los pedidos.',500)

@app.post('/backend/pedidos/admin_estado.php')
@admin_required
@require_csrf
def update_order_status():
    data=json_body(); pid=data.get('pedido_id'); status=data.get('estado')
    allowed={'pendiente','en_preparacion','enviado','entregado','cancelado'}
    if not isinstance(pid,str) or not ObjectId.is_valid(pid): return json_error('ID de pedido no válido.',400)
    if status not in allowed: return json_error('Estado no válido.',400)
    try:
        result=db().pedidos.update_one({'_id':ObjectId(pid)},{'$set':{'estado':status}})
        if not result.matched_count: return json_error('Pedido no encontrado.',404)
        return jsonify(ok=True,mensaje='Estado del pedido actualizado.')
    except Exception:
        app.logger.exception('Actualizar estado pedido'); return json_error('No se pudo actualizar el pedido.',500)

# Custom Knits Studio endpoints
@app.get('/backend/studio/modelos.php')
def studio_models():
    try:
        docs=db().studio_modelos.find({'activo':True},{'codigo':1,'nombre':1,'descripcion':1,'imagen':1,'modelo_3d':1,'piezas':1,'tamanos':1,'opciones':1}).sort('nombre',ASCENDING).limit(100)
        return jsonify(ok=True,modelos=[{k:p.get(k) for k in ('codigo','nombre','descripcion','imagen','modelo_3d','piezas','tamanos','opciones')} for p in docs])
    except Exception:
        app.logger.exception('Studio modelos'); return json_error('No se pudieron consultar los modelos.',500)

@app.post('/backend/studio/calcular_precio.php')
@login_required
@require_csrf
def studio_price():
    # The complete price calculation uses the same collections and validation rules as the PHP implementation.
    data=json_body(); model_code=data.get('modelo_codigo'); size_code=data.get('tamano_codigo')
    pieces=data.get('piezas',{}); extras=data.get('extras',[]); quantity=data.get('cantidad',1)
    valid_code=lambda x: isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,80}',x)
    if not valid_code(model_code) or not valid_code(size_code): return json_error('El modelo o tamaño no es válido.',400)
    if not isinstance(pieces,dict) or len(pieces)>30 or not isinstance(extras,list) or len(extras)>30 or not isinstance(quantity,int) or not 1<=quantity<=20:
        return json_error('Las opciones seleccionadas no son válidas.',400)
    if any(not valid_code(k) or not valid_code(v) for k,v in pieces.items()) or any(not valid_code(x) for x in extras):
        return json_error('Hay una selección no válida.',400)
    try:
        database=db(); model=database.studio_modelos.find_one({'codigo':model_code,'activo':True})
        if not model: return json_error('El modelo no existe o no está disponible.',404)
        size=next((s for s in model.get('tamanos',[]) if s.get('codigo')==size_code),None)
        if not size: return json_error('El tamaño no está permitido para este modelo.',400)
        allowed={p.get('codigo'):[c.get('codigo') for c in p.get('colores',[]) if c.get('codigo')] for p in model.get('piezas',[])}
        if any(k not in allowed or v not in allowed[k] for k,v in pieces.items()): return json_error('La combinación de piezas y colores no está permitida.',400)
        rules=database.studio_reglas_precio.find_one({'modelo_codigo':model_code,'estado':'publicada'},sort=[('version',DESCENDING)])
        if not rules: return json_error('Este modelo todavía no tiene reglas de precio publicadas.',409)
        multiplier=size.get('multiplicador_consumo',1); margin=rules.get('margen_objetivo'); labor_minutes=rules.get('mano_obra_minutos'); hourly=rules.get('mano_obra_tarifa_hora_cop'); waste=rules.get('desperdicio_porcentaje',0)
        vals=[multiplier,margin,labor_minutes,hourly,waste]
        if any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in vals) or multiplier<=0 or multiplier>10 or margin<0 or margin>=.8 or labor_minutes<0 or labor_minutes>100000 or hourly<0 or hourly>100000000 or waste<0 or waste>100:
            return json_error('Las reglas de precio del modelo están incompletas o son inválidas.',500)
        material_cost=0; material_breakdown=[]
        for rule in rules.get('materiales',[]):
            code=rule.get('codigo'); base=rule.get('cantidad_por_unidad')
            if not valid_code(code) or not isinstance(base,(int,float)) or base<0 or base>10000000: return json_error('Hay una regla de consumo de material inválida.',500)
            material=database.studio_materiales.find_one({'codigo':code,'activo':True})
            cost_unit=(material or {}).get('coste_por_unidad_cop')
            if not material or not isinstance(cost_unit,(int,float)) or cost_unit<0 or cost_unit>1_000_000_000: return json_error('Falta configurar un material activo con coste válido.',409)
            consumption=base*multiplier; cost=math.ceil(consumption*int(cost_unit)); material_cost+=cost
            material_breakdown.append({'codigo':code,'unidad':str(material.get('unidad','')),'consumo_estimado':consumption,'coste_cop':cost})
        waste_cost=math.ceil(material_cost*waste/100); labor_cost=math.ceil(labor_minutes/60*int(hourly))
        extra_rules={e.get('codigo'):e for e in rules.get('extras',[]) if e.get('codigo')}; extra_cost=0; extra_breakdown=[]
        for code in set(extras):
            item=extra_rules.get(code); cost=(item or {}).get('coste_cop')
            if not item or not isinstance(cost,(int,float)) or cost<0 or cost>1_000_000_000: return json_error('Un extra no está permitido o no tiene coste válido.',400)
            extra_cost+=int(cost); extra_breakdown.append({'codigo':code,'coste_cop':int(cost)})
        base_cost=material_cost+waste_cost+labor_cost+extra_cost
        if base_cost<=0 or base_cost>1_000_000_000: return json_error('El coste de fabricación debe configurarse antes de calcular el precio.',409)
        unit=math.ceil(base_cost/(1-margin)); total=unit*quantity
        if total>100_000_000_000: return json_error('El importe calculado supera el límite permitido.',400)
        return jsonify(ok=True,moneda='COP',modelo_codigo=model_code,cantidad=quantity,version_reglas=int(rules.get('version',1)),desglose={
            'materiales':material_breakdown,'coste_materiales_cop':material_cost,'coste_desperdicio_cop':waste_cost,'coste_mano_obra_cop':labor_cost,
            'extras':extra_breakdown,'coste_extras_cop':extra_cost,'coste_base_cop':base_cost,'margen_objetivo':float(margin),
            'precio_unitario_cop':unit,'total_cop':total},nota='Precio calculado con las reglas vigentes. La solicitud requiere revisión de fabricación.')
    except Exception:
        app.logger.exception('Studio calcular precio'); return json_error('No se pudo calcular el precio.',500)

# Serve existing CSS, JS, images, video and product uploads from their original relative paths.
@app.get('/<path:asset_path>')
def assets(asset_path):
    allowed_roots = {'frontend', 'img', 'uploads'}
    parts = Path(asset_path).parts
    if not parts or parts[0] not in allowed_roots or '..' in parts:
        abort(404)
    candidate=BASE_DIR/asset_path
    if candidate.is_file(): return send_from_directory(BASE_DIR, asset_path)
    abort(404)

@app.errorhandler(413)
def too_large(_): return json_error('El archivo supera el tamaño permitido.',413)

if __name__ == '__main__':
    app.run(host=os.getenv('HOST','127.0.0.1'), port=int(os.getenv('PORT','8000')), debug=os.getenv('FLASK_DEBUG','false').lower()=='true')
