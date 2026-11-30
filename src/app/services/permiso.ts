import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

@Injectable({
  providedIn: 'root'
})
export class PermisoService {
  private http = inject(HttpClient);
  private readonly API_URL = 'http://127.0.0.1:8000';

  // Municipalidad
  obtenerMunicipalidad(): Observable<any> {
    return this.http.get(`${this.API_URL}/municipalidad`);
  }

  // Vehículos y Clientes
  obtenerVehiculos(): Observable<any[]> {
    return this.http.get<any[]>(`${this.API_URL}/vehiculos`);
  }

  buscarPorPatente(patente: string): Observable<any> {
    return this.http.get(`${this.API_URL}/vehiculos/patente/${patente.trim().toUpperCase()}`);
  }

  registrarVehiculo(data: any): Observable<any> {
    return this.http.post(`${this.API_URL}/vehiculos`, data);
  }

  obtenerClientesAdmin(): Observable<any[]> {
    return this.http.get<any[]>(`${this.API_URL}/admin/clientes`);
  }

  // Tarifas y Cargos
  obtenerTarifas(periodo?: number): Observable<any[]> {
    const url = periodo ? `${this.API_URL}/tarifas?periodo=${periodo}` : `${this.API_URL}/tarifas`;
    return this.http.get<any[]>(url);
  }

  crearTarifa(data: any): Observable<any> {
    return this.http.post(`${this.API_URL}/tarifas`, data);
  }

  obtenerCargos(): Observable<any[]> {
    return this.http.get<any[]>(`${this.API_URL}/cargos`);
  }

  crearCargo(data: any): Observable<any> {
    return this.http.post(`${this.API_URL}/cargos`, data);
  }

  // Cotización, Compras y Cuotas
  cotizar(periodo: number, vehiculo_ids: number[], modalidad: 'TOTAL' | 'CUOTAS'): Observable<any> {
    return this.http.post(`${this.API_URL}/cotizar`, { periodo, vehiculo_ids, modalidad });
  }

  crearCompra(periodo: number, vehiculo_ids: number[], modalidad: 'TOTAL' | 'CUOTAS'): Observable<any> {
    return this.http.post(`${this.API_URL}/compras`, { periodo, vehiculo_ids, modalidad });
  }

  obtenerCompras(): Observable<any[]> {
    return this.http.get<any[]>(`${this.API_URL}/compras`);
  }

  obtenerCompraPorId(compraId: number): Observable<any> {
    return this.http.get(`${this.API_URL}/compras/${compraId}`);
  }

  pagarCuota(compraId: number, numeroCuota: number = 2): Observable<any> {
    return this.http.post(`${this.API_URL}/compras/${compraId}/pagar-cuota`, { numero_cuota: numeroCuota });
  }

  // Comprobante PDF real desde BD
  descargarComprobantePdf(comprobanteId: number): Observable<Blob> {
    return this.http.get(`${this.API_URL}/comprobantes/${comprobanteId}/pdf`, {
      responseType: 'blob'
    });
  }

  // Reinicio de datos de prueba (Admin)
  reiniciarSeedAdmin(forceReset: boolean = true): Observable<any> {
    return this.http.post(`${this.API_URL}/admin/seed-reset`, { force_reset: forceReset });
  }
}