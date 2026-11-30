from datetime import datetime, timezone
from math import ceil
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Header, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import (
    CargoAdicional,
    Cliente,
    Compra,
    Comprobante,
    Cuota,
    DetalleCompraVehiculo,
    Municipalidad,
    TarifaPermiso,
    Vehiculo,
)
from app.pdf_generator import generar_comprobante_pdf
from app.schemas import (
    CargoAdicionalCreate,
    CargoAdicionalOut,
    ClienteCreate,
    ClienteOut,
    CompraCreate,
    CompraOut,
    CotizacionRequest,
    CotizacionResponse,
    DetalleVehiculoCotizacion,
    LoginRequest,
    MunicipalidadOut,
    PagarCuotaRequest,
    SeedResetRequest,
    TarifaCreate,
    TarifaOut,
    TokenResponse,
    VehiculoCreate,
    VehiculoOut,
)
from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.seed import run_seed

app = FastAPI(
    title="API Permisos de Circulación - Ilustre Municipalidad de Linares",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:4200",
    "http://127.0.0.1:4200",
    "http://localhost:8100",
    "http://127.0.0.1:8100",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _normalizar_rut(rut: str) -> str:
    return rut.strip().upper().replace(".", "")


def _normalizar_patente(patente: str) -> str:
    return patente.strip().upper().replace("-", "").replace(" ", "")


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Cliente:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticación requerido.",
        )
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_access_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado.",
        )

    user_id = int(payload["sub"])
    user = db.query(Cliente).filter(Cliente.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado.",
        )
    return user


def require_admin(current_user: Cliente = Depends(get_current_user)) -> Cliente:
    if current_user.rol != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requieren permisos de administrador.",
        )
    return current_user


def _obtener_vehiculos_solicitud(
    db: Session,
    current_user: Cliente,
    vehiculo_ids: Optional[List[int]],
    patentes: Optional[List[str]],
) -> List[Vehiculo]:
    query = db.query(Vehiculo)
    if current_user.rol != "admin":
        query = query.filter(Vehiculo.cliente_id == current_user.id)

    vehiculos: List[Vehiculo] = []
    if vehiculo_ids:
        vehiculos = query.filter(Vehiculo.id.in_(vehiculo_ids)).all()
    elif patentes:
        pats = [_normalizar_patente(p) for p in patentes if p.strip()]
        vehiculos = query.filter(Vehiculo.patente.in_(pats)).all()
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes indicar vehiculo_ids o patentes para cotizar o comprar.",
        )

    if not vehiculos:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontraron vehículos válidos asociados al usuario.",
        )
    return vehiculos


def _calcular_cotizacion(
    db: Session,
    vehiculos: List[Vehiculo],
    periodo: int,
    modalidad: str,
) -> CotizacionResponse:
    muni = db.query(Municipalidad).first()
    if not muni:
        raise HTTPException(status_code=500, detail="Municipalidad no configurada.")

    hoy = datetime.now(timezone.utc).date()
    cargos_activos = (
        db.query(CargoAdicional)
        .filter(
            CargoAdicional.municipalidad_id == muni.id,
            CargoAdicional.activo.is_(True),
        )
        .all()
    )

    cargos_vigentes = []
    for c in cargos_activos:
        if c.vigencia_desde and hoy < c.vigencia_desde:
            continue
        if c.vigencia_hasta and hoy > c.vigencia_hasta:
            continue
        cargos_vigentes.append(c)

    detalles: List[DetalleVehiculoCotizacion] = []
    subtotal_base = 0
    total_cargos = 0
    total_descuentos = 0

    for v in vehiculos:
        tarifa = (
            db.query(TarifaPermiso)
            .filter(
                TarifaPermiso.municipalidad_id == muni.id,
                TarifaPermiso.periodo == periodo,
                func.lower(TarifaPermiso.tipo_vehiculo) == v.tipo.strip().lower(),
                TarifaPermiso.activo.is_(True),
            )
            .first()
        )
        if not tarifa:
            tarifa = (
                db.query(TarifaPermiso)
                .filter(
                    TarifaPermiso.municipalidad_id == muni.id,
                    TarifaPermiso.periodo == periodo,
                    TarifaPermiso.activo.is_(True),
                )
                .first()
            )
        valor_base = int(tarifa.valor_base) if tarifa else 65000

        cargos_v = 0
        for cargo in cargos_vigentes:
            if cargo.tipo_calculo == "MONTO":
                cargos_v += int(cargo.valor)
            elif cargo.tipo_calculo == "PORCENTAJE":
                cargos_v += round(valor_base * (cargo.valor / 100.0))

        descuento_v = 0
        total_v = max(0, valor_base + cargos_v - descuento_v)

        subtotal_base += valor_base
        total_cargos += cargos_v
        total_descuentos += descuento_v

        detalles.append(
            DetalleVehiculoCotizacion(
                vehiculo_id=v.id,
                patente=v.patente,
                tipo=v.tipo,
                marca=v.marca,
                modelo=v.modelo,
                anio=v.anio,
                valor_base=valor_base,
                cargos_adicionales=cargos_v,
                descuento=descuento_v,
                total_vehiculo=total_v,
            )
        )

    monto_total = subtotal_base + total_cargos - total_descuentos
    if modalidad == "CUOTAS":
        cuota_1 = ceil(monto_total / 2)
        cuota_2 = monto_total - cuota_1
    else:
        cuota_1 = monto_total
        cuota_2 = 0

    return CotizacionResponse(
        periodo=periodo,
        modalidad=modalidad,
        cantidad_vehiculos=len(detalles),
        subtotal_base=subtotal_base,
        total_cargos=total_cargos,
        total_descuentos=total_descuentos,
        monto_total=monto_total,
        monto_cuota_1=cuota_1,
        monto_cuota_2=cuota_2,
        detalle_vehiculos=detalles,
    )


def _generar_folio(db: Session, periodo: int) -> str:
    total_actual = db.query(func.count(Comprobante.id)).scalar() or 0
    return f"LIN-{periodo}-{total_actual + 1:06d}"


@app.get("/health")
def health_check():
    return {"status": "ok", "servicio": "Permisos de Circulación Linares"}


# -------------------- AUTENTICACIÓN --------------------


@app.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: ClienteCreate, db: Session = Depends(get_db)):
    rut_norm = _normalizar_rut(payload.rut)
    correo_norm = payload.correo.strip().lower()

    existe = (
        db.query(Cliente)
        .filter((Cliente.rut == rut_norm) | (func.lower(Cliente.correo) == correo_norm))
        .first()
    )
    if existe:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un usuario registrado con ese RUT o correo.",
        )

    nuevo = Cliente(
        rut=rut_norm,
        nombre=payload.nombre.strip(),
        correo=correo_norm,
        telefono=payload.telefono.strip() if payload.telefono else None,
        password_hash=hash_password(payload.password),
        rol="cliente",
    )
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)

    token = create_access_token({"sub": str(nuevo.id), "rol": nuevo.rol})
    return TokenResponse(access_token=token, usuario=ClienteOut.model_validate(nuevo))


@app.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    ident = payload.identificador.strip()
    ident_rut = _normalizar_rut(ident)
    ident_mail = ident.lower()

    user = (
        db.query(Cliente)
        .filter((Cliente.rut == ident_rut) | (func.lower(Cliente.correo) == ident_mail))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas.",
        )

    token = create_access_token({"sub": str(user.id), "rol": user.rol})
    return TokenResponse(access_token=token, usuario=ClienteOut.model_validate(user))


@app.get("/auth/me", response_model=ClienteOut)
def get_me(current_user: Cliente = Depends(get_current_user)):
    return current_user


# -------------------- MUNICIPALIDAD, TARIFAS Y CARGOS --------------------


@app.get("/municipalidad", response_model=MunicipalidadOut)
def get_municipalidad(db: Session = Depends(get_db)):
    muni = db.query(Municipalidad).first()
    if not muni:
        raise HTTPException(status_code=404, detail="Municipalidad no encontrada.")
    return muni


@app.get("/tarifas", response_model=List[TarifaOut])
def listar_tarifas(periodo: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(TarifaPermiso)
    if periodo is not None:
        q = q.filter(TarifaPermiso.periodo == periodo)
    return q.order_by(TarifaPermiso.periodo.desc(), TarifaPermiso.tipo_vehiculo.asc()).all()


@app.post("/tarifas", response_model=TarifaOut, status_code=status.HTTP_201_CREATED)
def crear_tarifa(
    payload: TarifaCreate,
    db: Session = Depends(get_db),
    _: Cliente = Depends(require_admin),
):
    muni = db.query(Municipalidad).first()
    tarifa = TarifaPermiso(
        municipalidad_id=muni.id,
        periodo=payload.periodo,
        tipo_vehiculo=payload.tipo_vehiculo.strip().upper(),
        valor_base=payload.valor_base,
        activo=payload.activo,
    )
    db.add(tarifa)
    db.commit()
    db.refresh(tarifa)
    return tarifa


@app.get("/cargos", response_model=List[CargoAdicionalOut])
def listar_cargos(db: Session = Depends(get_db)):
    return db.query(CargoAdicional).order_by(CargoAdicional.id.asc()).all()


@app.post("/cargos", response_model=CargoAdicionalOut, status_code=status.HTTP_201_CREATED)
def crear_cargo(
    payload: CargoAdicionalCreate,
    db: Session = Depends(get_db),
    _: Cliente = Depends(require_admin),
):
    muni = db.query(Municipalidad).first()
    cargo = CargoAdicional(
        municipalidad_id=muni.id,
        descripcion=payload.descripcion.strip(),
        tipo_calculo=payload.tipo_calculo,
        valor=payload.valor,
        vigencia_desde=payload.vigencia_desde,
        vigencia_hasta=payload.vigencia_hasta,
        activo=payload.activo,
    )
    db.add(cargo)
    db.commit()
    db.refresh(cargo)
    return cargo


# -------------------- VEHÍCULOS --------------------


@app.get("/vehiculos", response_model=List[VehiculoOut])
def listar_vehiculos(
    current_user: Cliente = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Vehiculo)
    if current_user.rol != "admin":
        q = q.filter(Vehiculo.cliente_id == current_user.id)
    return q.order_by(Vehiculo.id.asc()).all()


@app.get("/vehiculos/patente/{patente}", response_model=VehiculoOut)
def buscar_por_patente(
    patente: str,
    current_user: Cliente = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pat = _normalizar_patente(patente)
    veh = db.query(Vehiculo).filter(Vehiculo.patente == pat).first()
    if not veh:
        raise HTTPException(status_code=404, detail="Vehículo no encontrado.")
    if current_user.rol != "admin" and veh.cliente_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a este vehículo.")
    return veh


@app.post("/vehiculos", response_model=VehiculoOut, status_code=status.HTTP_201_CREATED)
def registrar_vehiculo(
    payload: VehiculoCreate,
    current_user: Cliente = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pat = _normalizar_patente(payload.patente)
    existe = db.query(Vehiculo).filter(Vehiculo.patente == pat).first()
    if existe:
        raise HTTPException(
            status_code=400,
            detail=f"La patente {pat} ya está registrada en el sistema.",
        )

    muni = db.query(Municipalidad).first()
    owner_id = (
        payload.cliente_id
        if (current_user.rol == "admin" and payload.cliente_id)
        else current_user.id
    )

    veh = Vehiculo(
        cliente_id=owner_id,
        municipalidad_id=muni.id,
        patente=pat,
        tipo=payload.tipo.strip().upper(),
        marca=payload.marca.strip(),
        modelo=payload.modelo.strip(),
        anio=payload.anio,
        estado_permiso="PENDIENTE",
    )
    db.add(veh)
    db.commit()
    db.refresh(veh)
    return veh


# -------------------- COTIZACIÓN, COMPRAS Y PAGOS --------------------


@app.post("/cotizar", response_model=CotizacionResponse)
def cotizar_permiso(
    payload: CotizacionRequest,
    current_user: Cliente = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehiculos = _obtener_vehiculos_solicitud(
        db, current_user, payload.vehiculo_ids, payload.patentes
    )
    return _calcular_cotizacion(db, vehiculos, payload.periodo, payload.modalidad)


@app.get("/compras", response_model=List[CompraOut])
def listar_compras(
    current_user: Cliente = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Compra)
    if current_user.rol != "admin":
        q = q.filter(Compra.cliente_id == current_user.id)
    return q.order_by(Compra.id.desc()).all()


@app.get("/compras/{compra_id}", response_model=CompraOut)
def obtener_compra(
    compra_id: int,
    current_user: Cliente = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    compra = db.query(Compra).filter(Compra.id == compra_id).first()
    if not compra:
        raise HTTPException(status_code=404, detail="Compra no encontrada.")
    if current_user.rol != "admin" and compra.cliente_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a esta compra.")
    return compra


@app.post("/compras", response_model=CompraOut, status_code=status.HTTP_201_CREATED)
def crear_compra(
    payload: CompraCreate,
    current_user: Cliente = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    vehiculos = _obtener_vehiculos_solicitud(
        db, current_user, payload.vehiculo_ids, payload.patentes
    )
    cotizacion = _calcular_cotizacion(db, vehiculos, payload.periodo, payload.modalidad)
    muni = db.query(Municipalidad).first()
    ahora = datetime.now(timezone.utc)

    cliente_id_compra = vehiculos[0].cliente_id

    if payload.modalidad == "TOTAL":
        monto_pagado_inicial = cotizacion.monto_total
        saldo_inicial = 0
        estado_compra = "PAGADO"
        estado_vehiculo = "PAGADO_TOTAL"
    else:
        monto_pagado_inicial = cotizacion.monto_cuota_1
        saldo_inicial = cotizacion.monto_cuota_2
        estado_compra = "PARCIAL"
        estado_vehiculo = "PAGADO_CUOTA_1"

    compra = Compra(
        cliente_id=cliente_id_compra,
        municipalidad_id=muni.id,
        periodo=payload.periodo,
        modalidad=payload.modalidad,
        monto_total=cotizacion.monto_total,
        monto_pagado=monto_pagado_inicial,
        saldo_pendiente=saldo_inicial,
        estado=estado_compra,
        fecha_creacion=ahora,
        usuario_registro=current_user.correo,
    )
    db.add(compra)
    db.flush()

    veh_map = {v.id: v for v in vehiculos}
    for det in cotizacion.detalle_vehiculos:
        db.add(
            DetalleCompraVehiculo(
                compra_id=compra.id,
                vehiculo_id=det.vehiculo_id,
                patente_snapshot=det.patente,
                valor_base_snapshot=det.valor_base,
                cargos_snapshot=det.cargos_adicionales,
                descuento_snapshot=det.descuento,
                total_vehiculo_snapshot=det.total_vehiculo,
            )
        )
        veh_obj = veh_map.get(det.vehiculo_id)
        if veh_obj:
            veh_obj.estado_permiso = estado_vehiculo

    cuota_1_obj = None
    if payload.modalidad == "CUOTAS":
        cuota_1_obj = Cuota(
            compra_id=compra.id,
            numero_cuota=1,
            monto=cotizacion.monto_cuota_1,
            estado="PAGADA",
            fecha_pago=ahora,
        )
        cuota_2_obj = Cuota(
            compra_id=compra.id,
            numero_cuota=2,
            monto=cotizacion.monto_cuota_2,
            estado="PENDIENTE",
            fecha_pago=None,
        )
        db.add(cuota_1_obj)
        db.add(cuota_2_obj)
        db.flush()

    comprobante = Comprobante(
        folio=_generar_folio(db, payload.periodo),
        compra_id=compra.id,
        cuota_id=cuota_1_obj.id if cuota_1_obj else None,
        numero_cuota=1 if payload.modalidad == "CUOTAS" else 0,
        monto_pagado=monto_pagado_inicial,
        modalidad=payload.modalidad,
        fecha_pago=ahora,
        usuario_registro=current_user.correo,
    )
    db.add(comprobante)
    db.commit()
    db.refresh(compra)
    return compra


@app.post("/compras/{compra_id}/pagar-cuota", response_model=CompraOut)
def pagar_cuota(
    compra_id: int,
    payload: PagarCuotaRequest,
    current_user: Cliente = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    compra = db.query(Compra).filter(Compra.id == compra_id).first()
    if not compra:
        raise HTTPException(status_code=404, detail="Compra no encontrada.")
    if current_user.rol != "admin" and compra.cliente_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a esta compra.")
    if compra.modalidad != "CUOTAS":
        raise HTTPException(status_code=400, detail="Esta compra no está en modalidad de cuotas.")

    cuota = (
        db.query(Cuota)
        .filter(Cuota.compra_id == compra.id, Cuota.numero_cuota == payload.numero_cuota)
        .first()
    )
    if not cuota:
        raise HTTPException(status_code=404, detail="Cuota no encontrada.")
    if cuota.estado == "PAGADA":
        raise HTTPException(status_code=400, detail="Esta cuota ya se encuentra pagada.")

    ahora = datetime.now(timezone.utc)
    cuota.estado = "PAGADA"
    cuota.fecha_pago = ahora

    compra.monto_pagado += cuota.monto
    compra.saldo_pendiente = max(0, compra.monto_total - compra.monto_pagado)
    if compra.saldo_pendiente == 0:
        compra.estado = "PAGADO"
        for det in compra.detalles:
            if det.vehiculo:
                det.vehiculo.estado_permiso = "PAGADO_TOTAL"

    comprobante = Comprobante(
        folio=_generar_folio(db, compra.periodo),
        compra_id=compra.id,
        cuota_id=cuota.id,
        numero_cuota=cuota.numero_cuota,
        monto_pagado=cuota.monto,
        modalidad=compra.modalidad,
        fecha_pago=ahora,
        usuario_registro=current_user.correo,
    )
    db.add(comprobante)
    db.commit()
    db.refresh(compra)
    return compra


# -------------------- COMPROBANTES PDF --------------------


@app.get("/comprobantes/{comprobante_id}/pdf")
def descargar_comprobante_pdf(
    comprobante_id: int,
    current_user: Cliente = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    comp = db.query(Comprobante).filter(Comprobante.id == comprobante_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Comprobante no encontrado.")

    compra = comp.compra
    if current_user.rol != "admin" and compra.cliente_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tienes acceso a este comprobante.")

    cliente = compra.cliente
    muni = compra.municipalidad

    detalles_pdf = []
    for d in compra.detalles:
        veh = d.vehiculo
        detalles_pdf.append(
            {
                "patente": d.patente_snapshot,
                "tipo": veh.tipo if veh else "VEHÍCULO",
                "marca": veh.marca if veh else "",
                "modelo": veh.modelo if veh else "",
                "anio": veh.anio if veh else "",
                "valor_base": d.valor_base_snapshot,
                "cargos": d.cargos_snapshot,
                "total": d.total_vehiculo_snapshot,
            }
        )

    pdf_bytes = generar_comprobante_pdf(comp, compra, cliente, muni, detalles_pdf)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="comprobante_{comp.folio}.pdf"'
        },
    )


# -------------------- ADMINISTRACIÓN --------------------


@app.get("/admin/clientes", response_model=List[ClienteOut])
def listar_clientes(
    db: Session = Depends(get_db),
    _: Cliente = Depends(require_admin),
):
    return db.query(Cliente).order_by(Cliente.id.asc()).all()


@app.post("/admin/seed-reset")
def resetear_seed(
    payload: SeedResetRequest,
    db: Session = Depends(get_db),
    _: Cliente = Depends(require_admin),
):
    if payload.force_reset:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
    run_seed(db)
    return {"mensaje": "Datos iniciales verificados/restaurados correctamente."}
