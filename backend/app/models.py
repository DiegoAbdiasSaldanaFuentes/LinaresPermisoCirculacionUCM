from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import relationship
from app.database import Base


class Municipalidad(Base):
    __tablename__ = "municipalidades"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), nullable=False)
    direccion = Column(String(200), nullable=False)
    telefono = Column(String(50), nullable=False)
    lema = Column(String(200), nullable=False)

    vehiculos = relationship("Vehiculo", back_populates="municipalidad")
    tarifas = relationship("TarifaPermiso", back_populates="municipalidad")
    cargos = relationship("CargoAdicional", back_populates="municipalidad")
    compras = relationship("Compra", back_populates="municipalidad")


class Cliente(Base):
    __tablename__ = "clientes"

    id = Column(Integer, primary_key=True, index=True)
    rut = Column(String(20), unique=True, index=True, nullable=False)
    nombre = Column(String(150), nullable=False)
    correo = Column(String(150), unique=True, index=True, nullable=False)
    telefono = Column(String(30), nullable=True)
    password_hash = Column(String(255), nullable=False)
    rol = Column(String(20), nullable=False, default="cliente")

    vehiculos = relationship("Vehiculo", back_populates="cliente")
    compras = relationship("Compra", back_populates="cliente")


class Vehiculo(Base):
    __tablename__ = "vehiculos"

    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    municipalidad_id = Column(Integer, ForeignKey("municipalidades.id"), nullable=False)
    patente = Column(String(15), unique=True, index=True, nullable=False)
    tipo = Column(String(50), nullable=False)
    marca = Column(String(80), nullable=False)
    modelo = Column(String(80), nullable=False)
    anio = Column(Integer, nullable=False)
    estado_permiso = Column(String(30), nullable=False, default="PENDIENTE")

    cliente = relationship("Cliente", back_populates="vehiculos")
    municipalidad = relationship("Municipalidad", back_populates="vehiculos")
    detalles_compra = relationship("DetalleCompraVehiculo", back_populates="vehiculo")


class TarifaPermiso(Base):
    __tablename__ = "tarifas_permiso"

    id = Column(Integer, primary_key=True, index=True)
    municipalidad_id = Column(Integer, ForeignKey("municipalidades.id"), nullable=False)
    periodo = Column(Integer, nullable=False, index=True)
    tipo_vehiculo = Column(String(50), nullable=False)
    valor_base = Column(Integer, nullable=False)
    activo = Column(Boolean, nullable=False, default=True)

    municipalidad = relationship("Municipalidad", back_populates="tarifas")


class CargoAdicional(Base):
    __tablename__ = "cargos_adicionales"

    id = Column(Integer, primary_key=True, index=True)
    municipalidad_id = Column(Integer, ForeignKey("municipalidades.id"), nullable=False)
    descripcion = Column(String(200), nullable=False)
    tipo_calculo = Column(String(20), nullable=False)
    valor = Column(Integer, nullable=False)
    vigencia_desde = Column(Date, nullable=True)
    vigencia_hasta = Column(Date, nullable=True)
    activo = Column(Boolean, nullable=False, default=True)

    municipalidad = relationship("Municipalidad", back_populates="cargos")


class Compra(Base):
    __tablename__ = "compras"

    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"), nullable=False)
    municipalidad_id = Column(Integer, ForeignKey("municipalidades.id"), nullable=False)
    periodo = Column(Integer, nullable=False)
    modalidad = Column(String(20), nullable=False)
    monto_total = Column(Integer, nullable=False)
    monto_pagado = Column(Integer, nullable=False, default=0)
    saldo_pendiente = Column(Integer, nullable=False, default=0)
    estado = Column(String(30), nullable=False, default="PENDIENTE_PAGO")
    fecha_creacion = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    usuario_registro = Column(String(150), nullable=False)

    cliente = relationship("Cliente", back_populates="compras")
    municipalidad = relationship("Municipalidad", back_populates="compras")
    detalles = relationship(
        "DetalleCompraVehiculo", back_populates="compra", cascade="all, delete-orphan"
    )
    cuotas = relationship(
        "Cuota", back_populates="compra", cascade="all, delete-orphan"
    )
    comprobantes = relationship(
        "Comprobante", back_populates="compra", cascade="all, delete-orphan"
    )


class DetalleCompraVehiculo(Base):
    __tablename__ = "detalle_compra_vehiculo"

    id = Column(Integer, primary_key=True, index=True)
    compra_id = Column(Integer, ForeignKey("compras.id"), nullable=False)
    vehiculo_id = Column(Integer, ForeignKey("vehiculos.id"), nullable=False)
    patente_snapshot = Column(String(15), nullable=False)
    valor_base_snapshot = Column(Integer, nullable=False)
    cargos_snapshot = Column(Integer, nullable=False, default=0)
    descuento_snapshot = Column(Integer, nullable=False, default=0)
    total_vehiculo_snapshot = Column(Integer, nullable=False)

    compra = relationship("Compra", back_populates="detalles")
    vehiculo = relationship("Vehiculo", back_populates="detalles_compra")


class Cuota(Base):
    __tablename__ = "cuotas"

    id = Column(Integer, primary_key=True, index=True)
    compra_id = Column(Integer, ForeignKey("compras.id"), nullable=False)
    numero_cuota = Column(Integer, nullable=False)
    monto = Column(Integer, nullable=False)
    estado = Column(String(20), nullable=False, default="PENDIENTE")
    fecha_pago = Column(DateTime(timezone=True), nullable=True)

    compra = relationship("Compra", back_populates="cuotas")
    comprobantes = relationship("Comprobante", back_populates="cuota")


class Comprobante(Base):
    __tablename__ = "comprobantes"

    id = Column(Integer, primary_key=True, index=True)
    folio = Column(String(30), unique=True, index=True, nullable=False)
    compra_id = Column(Integer, ForeignKey("compras.id"), nullable=False)
    cuota_id = Column(Integer, ForeignKey("cuotas.id"), nullable=True)
    numero_cuota = Column(Integer, nullable=False)
    monto_pagado = Column(Integer, nullable=False)
    modalidad = Column(String(20), nullable=False)
    fecha_pago = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    usuario_registro = Column(String(150), nullable=False)

    compra = relationship("Compra", back_populates="comprobantes")
    cuota = relationship("Cuota", back_populates="comprobantes")
