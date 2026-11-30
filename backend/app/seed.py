from datetime import date
from sqlalchemy.orm import Session
from app.models import (
    Municipalidad,
    Cliente,
    Vehiculo,
    TarifaPermiso,
    CargoAdicional,
    Compra,
    DetalleCompraVehiculo,
    Cuota,
    Comprobante,
)
from app.security import hash_password


def run_seed(db: Session, force_reset: bool = False) -> None:
    if force_reset:
        db.query(Comprobante).delete()
        db.query(Cuota).delete()
        db.query(DetalleCompraVehiculo).delete()
        db.query(Compra).delete()
        db.query(Vehiculo).delete()
        db.query(CargoAdicional).delete()
        db.query(TarifaPermiso).delete()
        db.query(Cliente).delete()
        db.query(Municipalidad).delete()
        db.commit()

    if db.query(Municipalidad).first():
        return

    muni = Municipalidad(
        nombre="Ilustre Municipalidad de Linares",
        direccion="Kurt Moller 391, Linares",
        telefono="+56 73 2 564600",
        lema="Linares lo hacemos todos",
    )
    db.add(muni)
    db.flush()

    admin = Cliente(
        rut="11111111-1",
        nombre="Administrador Municipal Linares",
        correo="admin@linares.cl",
        telefono="+56 73 2 564600",
        password_hash=hash_password("Admin1234!"),
        rol="admin",
    )
    juan = Cliente(
        rut="12345678-9",
        nombre="Juan Pérez",
        correo="juan.perez@correo.cl",
        telefono="+56 9 8765 4321",
        password_hash=hash_password("Cliente1234!"),
        rol="cliente",
    )
    maria = Cliente(
        rut="98765432-1",
        nombre="María Gómez",
        correo="maria.gomez@correo.cl",
        telefono="+56 9 1234 5678",
        password_hash=hash_password("Cliente1234!"),
        rol="cliente",
    )
    db.add_all([admin, juan, maria])
    db.flush()

    v_juan_1 = Vehiculo(
        cliente_id=juan.id,
        municipalidad_id=muni.id,
        patente="ABCD12",
        tipo="Automóvil",
        marca="Toyota",
        modelo="Yaris",
        anio=2020,
        estado_permiso="PENDIENTE",
    )
    v_juan_2 = Vehiculo(
        cliente_id=juan.id,
        municipalidad_id=muni.id,
        patente="EFGH34",
        tipo="SUV",
        marca="Hyundai",
        modelo="Tucson",
        anio=2022,
        estado_permiso="PENDIENTE",
    )
    v_maria_1 = Vehiculo(
        cliente_id=maria.id,
        municipalidad_id=muni.id,
        patente="XYZW99",
        tipo="Automóvil",
        marca="Chevrolet",
        modelo="Sail",
        anio=2022,
        estado_permiso="PAGADO",
    )
    db.add_all([v_juan_1, v_juan_2, v_maria_1])
    db.flush()

    tarifas = [
        TarifaPermiso(municipalidad_id=muni.id, periodo=2026, tipo_vehiculo="Automóvil", valor_base=65000, activo=True),
        TarifaPermiso(municipalidad_id=muni.id, periodo=2026, tipo_vehiculo="Camioneta", valor_base=85000, activo=True),
        TarifaPermiso(municipalidad_id=muni.id, periodo=2026, tipo_vehiculo="SUV", valor_base=95000, activo=True),
        TarifaPermiso(municipalidad_id=muni.id, periodo=2026, tipo_vehiculo="Motocicleta", valor_base=32000, activo=True),
    ]
    db.add_all(tarifas)

    cargos = [
        CargoAdicional(
            municipalidad_id=muni.id,
            descripcion="Derecho emisión sello verde y documentación digital",
            tipo_calculo="MONTO",
            valor=3500,
            vigencia_desde=date(2026, 1, 1),
            vigencia_hasta=date(2026, 12, 31),
            activo=True,
        ),
        CargoAdicional(
            municipalidad_id=muni.id,
            descripcion="Aporte fondo común municipal (5%)",
            tipo_calculo="PORCENTAJE",
            valor=5,
            vigencia_desde=date(2026, 1, 1),
            vigencia_hasta=date(2026, 12, 31),
            activo=True,
        ),
    ]
    db.add_all(cargos)

    total_maria = 65000 + 3500 + round(65000 * 0.05)
    compra_maria = Compra(
        cliente_id=maria.id,
        municipalidad_id=muni.id,
        periodo=2026,
        modalidad="TOTAL",
        monto_total=total_maria,
        monto_pagado=total_maria,
        saldo_pendiente=0,
        estado="PAGADO",
        usuario_registro=maria.correo,
    )
    db.add(compra_maria)
    db.flush()

    db.add(
        DetalleCompraVehiculo(
            compra_id=compra_maria.id,
            vehiculo_id=v_maria_1.id,
            patente_snapshot=v_maria_1.patente,
            valor_base_snapshot=65000,
            cargos_snapshot=6750,
            descuento_snapshot=0,
            total_vehiculo_snapshot=total_maria,
        )
    )
    db.add(
        Comprobante(
            folio="LIN-2026-00001",
            compra_id=compra_maria.id,
            cuota_id=None,
            numero_cuota=0,
            monto_pagado=total_maria,
            modalidad="TOTAL",
            usuario_registro=maria.correo,
        )
    )

    db.commit()
