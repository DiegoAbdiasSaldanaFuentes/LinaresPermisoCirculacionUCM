import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { PermisoService } from '../../services/permiso';
import { AuthService } from '../../services/auth';
import { LoadingService } from '../../services/loading';
import { AlertService } from '../../services/alert';
import { LogService } from '../../services/log';

@Component({
  selector: 'app-admin-tarifas',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './admin-tarifas.html',
  styleUrl: './admin-tarifas.css'
})
export class AdminTarifas implements OnInit {
  private fb = inject(FormBuilder);
  private permisoService = inject(PermisoService);
  auth = inject(AuthService);
  private loading = inject(LoadingService);
  private alert = inject(AlertService);
  private log = inject(LogService);

  tarifas: any[] = [];
  cargos: any[] = [];

  tarifaForm = this.fb.group({
    periodo: [2026, [Validators.required, Validators.min(2020)]],
    tipo_vehiculo: ['', Validators.required],
    valor_base: [0, [Validators.required, Validators.min(1000)]],
    activo: [true]
  });

  cargoForm = this.fb.group({
    descripcion: ['', [Validators.required, Validators.minLength(3)]],
    tipo_calculo: ['MONTO', Validators.required],
    valor: [0, [Validators.required, Validators.min(1)]],
    activo: [true]
  });

  ngOnInit(): void {
    this.cargarTodo();
  }

  cargarTodo(): void {
    this.loading.mostrar('Cargando tarifas y cargos municipales...');
    this.permisoService.obtenerTarifas().subscribe({
      next: (t) => {
        this.tarifas = t;
        this.loading.ocultar();
      },
      error: () => this.loading.ocultar()
    });

    this.permisoService.obtenerCargos().subscribe({
      next: (c) => (this.cargos = c),
      error: () => {}
    });
  }

  guardarTarifa(): void {
    if (this.tarifaForm.invalid) {
      this.tarifaForm.markAllAsTouched();
      return;
    }

    this.loading.mostrar('Guardando tarifa...');
    this.permisoService.crearTarifa(this.tarifaForm.value).subscribe({
      next: () => {
        this.loading.ocultar();
        this.log.info('ADMIN_TARIFA', `Tarifa creada para ${this.tarifaForm.value.tipo_vehiculo}`);
        this.alert.exito('Tarifa guardada en la base de datos.');
        this.tarifaForm.reset({ periodo: 2026, tipo_vehiculo: '', valor_base: 0, activo: true });
        this.cargarTodo();
      },
      error: (err) => {
        this.loading.ocultar();
        this.alert.error(err?.error?.detail || 'Error al crear la tarifa.');
      }
    });
  }

  guardarCargo(): void {
    if (this.cargoForm.invalid) {
      this.cargoForm.markAllAsTouched();
      return;
    }

    this.loading.mostrar('Guardando cargo adicional...');
    this.permisoService.crearCargo(this.cargoForm.value).subscribe({
      next: () => {
        this.loading.ocultar();
        this.log.info('ADMIN_CARGO', `Cargo creado: ${this.cargoForm.value.descripcion}`);
        this.alert.exito('Cargo adicional guardado correctamente.');
        this.cargoForm.reset({ descripcion: '', tipo_calculo: 'MONTO', valor: 0, activo: true });
        this.cargarTodo();
      },
      error: (err) => {
        this.loading.ocultar();
        this.alert.error(err?.error?.detail || 'Error al crear el cargo.');
      }
    });
  }

  reiniciarDatosPrueba(): void {
    if (!confirm('¿Reiniciar la base de datos a los datos iniciales de prueba?')) return;
    this.loading.mostrar('Reiniciando datos iniciales...');
    this.permisoService.reiniciarSeedAdmin(true).subscribe({
      next: () => {
        this.loading.ocultar();
        this.log.warn('SEED_RESET', 'Datos de prueba reiniciados por administrador');
        this.alert.exito('Base de datos reiniciada con los datos de prueba.');
        this.cargarTodo();
      },
      error: (err) => {
        this.loading.ocultar();
        this.alert.error(err?.error?.detail || 'No se pudo reiniciar la base de datos.');
      }
    });
  }
}