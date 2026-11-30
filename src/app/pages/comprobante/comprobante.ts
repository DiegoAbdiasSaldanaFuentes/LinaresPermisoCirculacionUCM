import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterLink } from '@angular/router';
import { PermisoService } from '../../services/permiso';
import { LoadingService } from '../../services/loading';
import { AlertService } from '../../services/alert';
import { LogService } from '../../services/log';

@Component({
  selector: 'app-comprobante',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './comprobante.html'
})
export class ComprobanteComponent implements OnInit {
  private router = inject(Router);
  private permisoService = inject(PermisoService);
  private loading = inject(LoadingService);
  private alert = inject(AlertService);
  private log = inject(LogService);

  compra: any = null;
  comprobante: any = null;

  ngOnInit(): void {
    const state = window.history.state;
    if (state && (state.compra || state.comprobante)) {
      this.compra = state.compra || null;
      this.comprobante =
        state.comprobante ||
        (this.compra?.comprobantes?.length
          ? this.compra.comprobantes[this.compra.comprobantes.length - 1]
          : null);
    } else {
      this.router.navigate(['/historial']);
    }
  }

  descargarPdf(): void {
    if (!this.comprobante?.id) {
      this.alert.advertencia('No se encontró el identificador del comprobante para descargar el PDF.');
      return;
    }

    this.loading.mostrar('Generando comprobante PDF desde la base de datos...');
    this.log.info('PDF', `Descargando PDF del comprobante #${this.comprobante.id} (${this.comprobante.folio})`);

    this.permisoService.descargarComprobantePdf(this.comprobante.id).subscribe({
      next: (blob) => {
        this.loading.ocultar();
        const url = window.URL.createObjectURL(blob);
        const enlace = document.createElement('a');
        enlace.href = url;
        enlace.download = `comprobante_${this.comprobante.folio || this.comprobante.id}.pdf`;
        enlace.click();
        window.URL.revokeObjectURL(url);
        this.alert.exito('Boleta PDF descargada correctamente.');
      },
      error: () => {
        this.loading.ocultar();
        this.log.error('PDF', `Error al descargar PDF del comprobante #${this.comprobante.id}`);
        this.alert.error('No se pudo descargar el PDF desde el servidor.');
      }
    });
  }
}