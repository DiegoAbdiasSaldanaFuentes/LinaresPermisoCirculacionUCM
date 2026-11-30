import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../services/auth';
import { LoadingService } from '../../services/loading';
import { AlertService } from '../../services/alert';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [ReactiveFormsModule],
  templateUrl: './login.html',
  styleUrl: './login.css'
})
export class Login {
  private fb = inject(FormBuilder);
  private auth = inject(AuthService);
  private loading = inject(LoadingService);
  private alert = inject(AlertService);
  private router = inject(Router);

  loginForm = this.fb.group({
    identificador: ['', [Validators.required, Validators.minLength(4)]],
    password: ['', [Validators.required, Validators.minLength(4)]]
  });

  ingresar(): void {
    if (this.loginForm.invalid) {
      this.loginForm.markAllAsTouched();
      this.alert.advertencia('Completa tu correo/RUT y contraseña para ingresar.');
      return;
    }

    const identificador = this.loginForm.value.identificador!.trim();
    const password = this.loginForm.value.password!;

    this.loading.mostrar('Validando credenciales...');
    this.auth.login(identificador, password).subscribe({
      next: (res) => {
        this.loading.ocultar();
        this.alert.exito(`Bienvenido/a, ${res.usuario.nombre}.`);
        this.router.navigate(['/consulta']);
      },
      error: (err) => {
        this.loading.ocultar();
        this.alert.error(err?.error?.detail || 'Credenciales incorrectas o servidor no disponible.');
      }
    });
  }
}