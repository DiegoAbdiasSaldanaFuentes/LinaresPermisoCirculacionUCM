import { Component, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { PermisoService } from '../../services/permiso';
import { VehiculoPermiso, ComprobantePago } from '../../models/permiso';

@Component({
  selector: 'app-pago',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './pago.html'
})
export class PagoComponent implements OnInit {
  private permisoService = inject(PermisoService);
  private router = inject(Router);

  vehiculo: VehiculoPermiso | null = null;
  tarjeta = { numero: '', titular: '', vencimiento: '', cvv: '' };
  enviando: boolean = false;

  ngOnInit(): void {
    const navegacion = window.history.state;
    if (navegacion && navegacion.vehiculo) {
      this.vehiculo = navegacion.vehiculo;
    } else {
      this.router.navigate(['/consulta']);
    }
  }

  procesarPago(): void {
    if (!this.vehiculo || this.enviando) return;

    const nuevoComprobante: ComprobantePago = {
      idTransaccion: 'TRX-' + Math.floor(100000 + Math.random() * 900000),
      fechaPago: new Date().toLocaleString(),
      patente: this.vehiculo.patente,
      rutPropietario: this.vehiculo.rutPropietario,
      monto: this.vehiculo.monto,
      municipalidad: this.vehiculo.municipalidad,
      estado: 'APROBADO'
    };

    this.enviando = true;
    this.permisoService.registrarPago(nuevoComprobante).subscribe({
      next: (comprobanteGuardado) => {
        this.enviando = false;
        if (comprobanteGuardado) {
          this.router.navigate(['/comprobante'], { state: { comprobante: comprobanteGuardado } });
        } else {
          alert('Ocurrió un error al procesar el pago en el sistema.');
        }
      },
      error: () => {
        this.enviando = false;
        alert('Ocurrió un error al procesar el pago en el sistema.');
      }
    });
  }
}