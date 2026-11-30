import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { PermisoService } from '../../services/permiso';
import { LoadingService } from '../../services/loading';
import { AlertService } from '../../services/alert';
import { LogService } from '../../services/log';

@Component({
  selector: 'app-pago',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './pago.html'
})
export class PagoComponent implements OnInit {
  private fb = inject(FormBuilder);
  private permisoService = inject(PermisoService);
  private loading = inject(LoadingService);
  private alert = inject(AlertService);
  private log = inject(LogService);
  private router = inject(Router);

  cotizacion: any = null;
  vehiculoIds: number[] = [];
  periodo: number = 2026;
  modalidad: 'TOTAL' | 'CUOTAS' = 'TOTAL';
  procesando = false;

  pagoForm = this.fb.group({
    titular: ['', [Validators.required, Validators.minLength(3)]],
    correoConfirmacion: ['', [Validators.required, Validators.email]],
    aceptaTerminos: [false, Validators.requiredTrue]
  });

  ngOnInit(): void {
    const state = window.history.state;
    if (state && state.cotizacion && state.vehiculo_ids?.length) {
      this.cotizacion = state.cotizacion;
      this.vehiculoIds = state.vehiculo_ids;
      this.periodo = state.periodo || 2026;
      this.modalidad = state.modalidad || 'TOTAL';
    } else {
      this.alert.advertencia('Primero selecciona y cotiza tus vehículos.');
      this.router.navigate(['/consulta']);
    }
  }

  confirmarPago(): void {
    if (this.pagoForm.invalid || this.procesando) {
      this.pagoForm.markAllAsTouched();
      return;
    }

    this.procesando = true;
    this.loading.mostrar('Registrando compra y emitiendo comprobante...');
    this.log.info('PAGO', `Confirmando compra (${this.modalidad}) para ${this.vehiculoIds.length} vehículo(s)`);

    this.permisoService.crearCompra(this.periodo, this.vehiculoIds, this.modalidad).subscribe({
      next: (compra) => {
        this.procesando = false;
        this.loading.ocultar();
        this.log.info('PAGO', `Compra #${compra.id} registrada correctamente`);
        this.alert.exito('Pago confirmado y guardado en la base de datos.');
        this.router.navigate(['/comprobante'], { state: { compra } });
      },
      error: (err) => {
        this.procesando = false;
        this.loading.ocultar();
        this.log.error('PAGO', `Error en pago: ${err?.error?.detail || 'Error de servidor'}`);
        this.alert.error(err?.error?.detail || 'No se pudo procesar el pago (posible permiso duplicado).');
      }
    });
  }
}