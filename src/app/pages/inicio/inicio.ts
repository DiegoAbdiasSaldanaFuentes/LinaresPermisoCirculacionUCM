import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth';
import { LogService } from '../../services/log';
import { LoadingService } from '../../services/loading';
import { AlertService } from '../../services/alert';

@Component({
  selector: 'app-inicio',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './inicio.html'
})
export class InicioComponent {
  auth = inject(AuthService);
  private log = inject(LogService);
  private loading = inject(LoadingService);
  private alert = inject(AlertService);

  probarConexionApi(): void {
    this.loading.mostrar('Verificando conexión con API...');
    this.log.probarPing().subscribe({
      next: () => {
        this.loading.ocultar();
        this.alert.exito('Conexión exitosa con la API de la Ilustre Municipalidad de Linares.');
      },
      error: () => {
        this.loading.ocultar();
        this.alert.error('No se pudo conectar con el servidor FastAPI (http://127.0.0.1:8000).');
      }
    });
  }
}