import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { PermisoService } from '../../services/permiso';
import { LoadingService } from '../../services/loading';
import { AlertService } from '../../services/alert';
import { LogService } from '../../services/log';

@Component({
  selector: 'app-historial',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './historial.html'
})
export class HistorialComponent implements OnInit {
  private permisoService = inject(PermisoService);
  private loading = inject(LoadingService);
  private alert = inject(AlertService);
  private log = inject(LogService);
  private router = inject(Router);

  compras: any[] = [];
  pagandoId: number | null = null;

  ngOnInit(): void {
    this.cargarHistorial();
  }

  cargarHistorial(): void {
    this.loading.mostrar('Cargando historial de compras...');
    this.log.info('HISTORIAL', 'Consultando historial de compras y cuotas');

    this.permisoService.obtenerCompras().subscribe({
      next: (data) => {
        this.compras = data;
        this.loading.ocultar();
      },
      error: (err) => {
        this.loading.ocultar();
        this.log.error('HISTORIAL', 'Error al cargar historial');
        this.alert.error(err?.error?.detail || 'No se pudo cargar el historial de pagos.');
      }
    });
  }

  tieneCuota2Pendiente(compra: any): boolean {
    if (compra.estado === 'PARCIALMENTE_PAGADO' || compra.saldo_pendiente > 0) return true;
    return (compra.cuotas || []).some((c: any) => c.numero_cuota === 2 && c.estado === 'PENDIENTE');
  }

  pagarSegundaCuota(compra: any): void {
    if (this.pagandoId === compra.id) return;
    if (!confirm(`¿Confirmar pago de la Cuota 2 ($${compra.saldo_pendiente}) para la compra #${compra.id}?`)) return;

    this.pagandoId = compra.id;
    this.loading.mostrar('Procesando pago de Cuota 2...');
    this.log.info('CUOTA_2', `Pagando segunda cuota de la compra #${compra.id}`);

    this.permisoService.pagarCuota(compra.id, 2).subscribe({
      next: (compraActualizada) => {
        this.pagandoId = null;
        this.loading.ocultar();
        this.log.info('CUOTA_2', `Cuota 2 saldada correctamente para compra #${compra.id}`);
        this.alert.exito('Segunda cuota pagada. Permiso saldado al 100%.');
        this.cargarHistorial();
        if (compraActualizada?.comprobantes?.length) {
          this.verBoleta(compraActualizada, compraActualizada.comprobantes[compraActualizada.comprobantes.length - 1]);
        }
      },
      error: (err) => {
        this.pagandoId = null;
        this.loading.ocultar();
        this.log.error('CUOTA_2', `Error al pagar cuota 2: ${err?.error?.detail || ''}`);
        this.alert.error(err?.error?.detail || 'No se pudo pagar la segunda cuota.');
      }
    });
  }

  verBoleta(compra: any, comprobante: any): void {
    this.router.navigate(['/comprobante'], { state: { compra, comprobante } });
  }

  descargarPdf(comprobante: any): void {
    this.loading.mostrar('Descargando PDF...');
    this.permisoService.descargarComprobantePdf(comprobante.id).subscribe({
      next: (blob) => {
        this.loading.ocultar();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `comprobante_${comprobante.folio || comprobante.id}.pdf`;
        a.click();
        window.URL.revokeObjectURL(url);
      },
      error: () => {
        this.loading.ocultar();
        this.alert.error('Error al descargar el comprobante PDF.');
      }
    });
  }
}