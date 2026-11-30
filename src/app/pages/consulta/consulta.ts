import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { PermisoService } from '../../services/permiso';
import { AuthService } from '../../services/auth';
import { LoadingService } from '../../services/loading';
import { AlertService } from '../../services/alert';
import { LogService } from '../../services/log';

@Component({
  selector: 'app-consulta',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './consulta.html'
})
export class ConsultaComponent implements OnInit {
  private fb = inject(FormBuilder);
  private permisoService = inject(PermisoService);
  auth = inject(AuthService);
  private loading = inject(LoadingService);
  private alert = inject(AlertService);
  private log = inject(LogService);
  private router = inject(Router);

  vehiculos: any[] = [];
  vehiculosFiltrados: any[] = [];
  clientes: any[] = [];
  seleccionadosIds: number[] = [];
  cotizacion: any = null;
  modalidad: 'TOTAL' | 'CUOTAS' = 'TOTAL';
  periodo: number = 2026;

  busquedaForm = this.fb.group({
    texto: [''],
    clienteId: ['']
  });

  ngOnInit(): void {
    this.cargarDatos();
  }

  cargarDatos(): void {
    this.loading.mostrar('Cargando vehículos...');
    this.log.info('CONSULTA', 'Consultando vehículos desde BD');

    this.permisoService.obtenerVehiculos().subscribe({
      next: (data) => {
        this.vehiculos = data;
        this.vehiculosFiltrados = data;
        this.loading.ocultar();
      },
      error: (err) => {
        this.loading.ocultar();
        this.log.error('CONSULTA', 'Error al cargar vehículos');
        this.alert.error(err?.error?.detail || 'No se pudieron cargar los vehículos.');
      }
    });

    if (this.auth.esAdmin()) {
      this.permisoService.obtenerClientesAdmin().subscribe({
        next: (lista) => (this.clientes = lista),
        error: () => {}
      });
    }
  }

  filtrar(): void {
    const texto = (this.busquedaForm.value.texto || '').trim().toLowerCase();
    const clienteId = this.busquedaForm.value.clienteId;

    this.vehiculosFiltrados = this.vehiculos.filter((v) => {
      const coincideCliente = !clienteId || String(v.cliente_id) === String(clienteId);
      const coincideTexto =
        !texto ||
        (v.patente || '').toLowerCase().includes(texto) ||
        (v.marca || '').toLowerCase().includes(texto) ||
        (v.modelo || '').toLowerCase().includes(texto);
      return coincideCliente && coincideTexto;
    });

    this.seleccionadosIds = [];
    this.cotizacion = null;
  }

  esElegible(v: any): boolean {
    const estado = (v.estado_permiso || v.estado || 'PENDIENTE').toUpperCase();
    return estado === 'PENDIENTE';
  }

  toggleSeleccion(v: any): void {
    if (!this.esElegible(v)) {
      this.alert.advertencia(`El vehículo ${v.patente} ya tiene un permiso pagado o en cuotas.`);
      return;
    }

    const idx = this.seleccionadosIds.indexOf(v.id);
    if (idx >= 0) {
      this.seleccionadosIds.splice(idx, 1);
    } else {
      this.seleccionadosIds.push(v.id);
    }
    this.cotizacion = null;
  }

  estaSeleccionado(id: number): boolean {
    return this.seleccionadosIds.includes(id);
  }

  cotizarSeleccionados(mod: 'TOTAL' | 'CUOTAS' = this.modalidad): void {
    if (this.seleccionadosIds.length === 0) {
      this.alert.advertencia('Selecciona al menos un vehículo pendiente para cotizar.');
      return;
    }

    this.modalidad = mod;
    this.loading.mostrar('Calculando cotización en el servidor...');
    this.log.info('COTIZAR', `Cotizando ${this.seleccionadosIds.length} vehículo(s) en modalidad ${mod}`);

    this.permisoService.cotizar(this.periodo, this.seleccionadosIds, mod).subscribe({
      next: (res) => {
        this.cotizacion = res;
        this.loading.ocultar();
        this.alert.exito('Cotización calculada correctamente desde la base de datos.');
      },
      error: (err) => {
        this.loading.ocultar();
        this.log.error('COTIZAR', 'Error al cotizar vehículos');
        this.alert.error(err?.error?.detail || 'No se pudo cotizar la selección.');
      }
    });
  }

  irAPagar(): void {
    if (!this.cotizacion) return;
    this.router.navigate(['/pago'], {
      state: {
        cotizacion: this.cotizacion,
        vehiculo_ids: [...this.seleccionadosIds],
        periodo: this.periodo,
        modalidad: this.modalidad
      }
    });
  }
}