import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, map, catchError, of } from 'rxjs';
import { VehiculoPermiso, ComprobantePago } from '../models/permiso';

@Injectable({
  providedIn: 'root'
})
export class PermisoService {
  private http = inject(HttpClient);
  private readonly apiUrl = 'http://127.0.0.1:8000';

  private normalizarVehiculo(raw: any): VehiculoPermiso {
    return {
      patente: (raw.patente ?? '').toUpperCase(),
      rutPropietario: raw.rutPropietario ?? raw.rut_propietario ?? raw.rut ?? '',
      nombrePropietario: raw.nombrePropietario ?? raw.nombre_propietario ?? raw.propietario ?? '',
      marca: raw.marca ?? '',
      modelo: raw.modelo ?? '',
      anio: Number(raw.anio ?? raw.ano ?? 0),
      monto: Number(raw.monto ?? raw.monto_total ?? raw.valor ?? 0),
      estado: raw.estado === 'PAGADO' ? 'PAGADO' : 'PENDIENTE',
      vigencia: Number(raw.vigencia ?? new Date().getFullYear()),
      municipalidad: raw.municipalidad ?? 'Ilustre Municipalidad de Linares',
    };
  }

  private normalizarComprobante(raw: any): ComprobantePago {
    return {
      idTransaccion: String(raw.idTransaccion ?? raw.id_transaccion ?? raw.codigo ?? raw.id ?? ''),
      fechaPago: String(raw.fechaPago ?? raw.fecha_pago ?? raw.fecha ?? new Date().toLocaleString()),
      patente: String(raw.patente ?? '').toUpperCase(),
      rutPropietario: String(raw.rutPropietario ?? raw.rut_propietario ?? raw.rut ?? ''),
      monto: Number(raw.monto ?? raw.monto_pagado ?? raw.total ?? 0),
      municipalidad: String(raw.municipalidad ?? 'Ilustre Municipalidad de Linares'),
      estado: 'APROBADO',
    };
  }

  buscarPorPatente(patente: string): Observable<VehiculoPermiso | null> {
    const patenteLimpia = patente.trim().toUpperCase();
    return this.http.get<any>(`${this.apiUrl}/vehiculos/patente/${encodeURIComponent(patenteLimpia)}`).pipe(
      map((data) => (data ? this.normalizarVehiculo(data) : null)),
      catchError(() => of(null))
    );
  }

  registrarPago(comprobante: ComprobantePago): Observable<ComprobantePago | null> {
    const payload = {
      patente: comprobante.patente.toUpperCase(),
      rut_propietario: comprobante.rutPropietario,
      monto: comprobante.monto,
      modalidad: 'TOTAL',
      id_transaccion: comprobante.idTransaccion,
      fecha_pago: comprobante.fechaPago,
    };

    return this.http.post<any>(`${this.apiUrl}/compras`, payload).pipe(
      map((res) => {
        if (!res) return comprobante;
        const compraObj = res.comprobante ?? res;
        return this.normalizarComprobante({
          ...comprobante,
          ...compraObj,
          patente: compraObj.patente ?? comprobante.patente,
          rutPropietario: compraObj.rutPropietario ?? compraObj.rut_propietario ?? comprobante.rutPropietario,
          monto: compraObj.monto ?? compraObj.monto_pagado ?? comprobante.monto,
          municipalidad: compraObj.municipalidad ?? comprobante.municipalidad,
          estado: 'APROBADO',
        });
      }),
      catchError((err) => {
        console.error('Error al registrar el pago en el backend:', err);
        return of(null);
      })
    );
  }

  obtenerHistorialPagos(): Observable<ComprobantePago[]> {
    return this.http.get<any[]>(`${this.apiUrl}/compras`).pipe(
      map((items) => (Array.isArray(items) ? items.map((item) => this.normalizarComprobante(item)) : [])),
      catchError((err) => {
        console.error('Error al obtener historial de pagos:', err);
        return of([]);
      })
    );
  }

  descargarComprobantePdf(comprobanteId: number): Observable<Blob> {
    return this.http.get(`${this.apiUrl}/comprobantes/${comprobanteId}/pdf`, {
      responseType: 'blob',
    });
  }
}