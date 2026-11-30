from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    identificador: str = Field(..., min_length=3, max_length=150)
    password: str = Field(..., min_length=4, max_length=128)


class ClienteCreate(BaseModel):
    rut: str = Field(..., min_length=7, max_length=20)
    nombre: str = Field(..., min_length=2, max_length=150)
    correo: EmailStr
    telefono: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(..., min_length=6, max_length=128)


class ClienteOut(BaseModel):
    id: int
    rut: str
    nombre: str
    correo: str
    telefono: Optional[str] = None
    rol: str

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: ClienteOut


class MunicipalidadOut(BaseModel):
    id: int
    nombre: str
    direccion: str
    telefono: str
    lema: str

    class Config:
        from_attributes = True


class VehiculoCreate(BaseModel):
    patente: str = Field(..., min_length=4, max_length=15)
    tipo: str = Field(..., min_length=2, max_length=50)
    marca: str = Field(..., min_length=1, max_length=80)
    modelo: str = Field(..., min_length=1, max_length=80)
    anio: int = Field(..., ge=1950, le=2030)
    cliente_id: Optional[int] = None


class VehiculoOut(BaseModel):
    id: int
    cliente_id: int
    municipalidad_id: int
    patente: str
    tipo: str
    marca: str
    modelo: str
    anio: int
    estado_permiso: str

    class Config:
        from_attributes = True


class TarifaCreate(BaseModel):
    periodo: int = Field(..., ge=2020, le=2035)
    tipo_vehiculo: str = Field(..., min_length=2, max_length=50)
    valor_base: int = Field(..., ge=0)
    activo: bool = True


class TarifaOut(BaseModel):
    id: int
    municipalidad_id: int
    periodo: int
    tipo_vehiculo: str
    valor_base: int
    activo: bool

    class Config:
        from_attributes = True


class CargoAdicionalCreate(BaseModel):
    descripcion: str = Field(..., min_length=3, max_length=200)
    tipo_calculo: str = Field(..., pattern="^(MONTO|PORCENTAJE)$")
    valor: int = Field(..., ge=0)
    vigencia_desde: Optional[date] = None
    vigencia_hasta: Optional[date] = None
    activo: bool = True


class CargoAdicionalOut(BaseModel):
    id: int
    municipalidad_id: int
    descripcion: str
    tipo_calculo: str
    valor: int
    vigencia_desde: Optional[date] = None
    vigencia_hasta: Optional[date] = None
    activo: bool

    class Config:
        from_attributes = True


class CotizacionRequest(BaseModel):
    periodo: int = Field(default=2026, ge=2020, le=2035)
    vehiculo_ids: Optional[List[int]] = None
    patentes: Optional[List[str]] = None
    modalidad: str = Field(default="TOTAL", pattern="^(TOTAL|CUOTAS)$")


class DetalleVehiculoCotizacion(BaseModel):
    vehiculo_id: int
    patente: str
    tipo: str
    marca: str
    modelo: str
    anio: int
    valor_base: int
    cargos_adicionales: int
    descuento: int
    total_vehiculo: int


class CotizacionResponse(BaseModel):
    periodo: int
    modalidad: str
    cantidad_vehiculos: int
    subtotal_base: int
    total_cargos: int
    total_descuentos: int
    monto_total: int
    monto_cuota_1: int
    monto_cuota_2: int
    detalle_vehiculos: List[DetalleVehiculoCotizacion]


class CompraCreate(BaseModel):
    periodo: int = Field(default=2026, ge=2020, le=2035)
    vehiculo_ids: Optional[List[int]] = None
    patentes: Optional[List[str]] = None
    modalidad: str = Field(default="TOTAL", pattern="^(TOTAL|CUOTAS)$")


class CuotaOut(BaseModel):
    id: int
    compra_id: int
    numero_cuota: int
    monto: int
    estado: str
    fecha_pago: Optional[datetime] = None

    class Config:
        from_attributes = True


class ComprobanteOut(BaseModel):
    id: int
    folio: str
    compra_id: int
    cuota_id: Optional[int] = None
    numero_cuota: int
    monto_pagado: int
    modalidad: str
    fecha_pago: datetime
    usuario_registro: str

    class Config:
        from_attributes = True


class DetalleCompraOut(BaseModel):
    id: int
    vehiculo_id: int
    patente_snapshot: str
    valor_base_snapshot: int
    cargos_snapshot: int
    descuento_snapshot: int
    total_vehiculo_snapshot: int

    class Config:
        from_attributes = True


class CompraOut(BaseModel):
    id: int
    cliente_id: int
    municipalidad_id: int
    periodo: int
    modalidad: str
    monto_total: int
    monto_pagado: int
    saldo_pendiente: int
    estado: str
    fecha_creacion: datetime
    usuario_registro: str
    detalles: List[DetalleCompraOut] = []
    cuotas: List[CuotaOut] = []
    comprobantes: List[ComprobanteOut] = []

    class Config:
        from_attributes = True


class PagarCuotaRequest(BaseModel):
    numero_cuota: int = Field(..., ge=1, le=2)


class SeedResetRequest(BaseModel):
    force_reset: bool = False
