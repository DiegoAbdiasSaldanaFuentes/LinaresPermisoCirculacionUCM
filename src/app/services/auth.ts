import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap } from 'rxjs';
import { UsuarioSesion } from '../models/permiso';
import { LogService } from './log';

export interface AuthResponse {
  access_token: string;
  token_type?: string;
  usuario: UsuarioSesion;
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private http = inject(HttpClient);
  private log = inject(LogService);
  private readonly API_URL = 'http://127.0.0.1:8000';

  usuarioActual = signal<UsuarioSesion | null>(this.leerUsuario());

  private leerUsuario(): UsuarioSesion | null {
    const raw = sessionStorage.getItem('usuario_linares');
    return raw ? JSON.parse(raw) : null;
  }

  login(identificador: string, password: string): Observable<AuthResponse> {
    this.log.info('LOGIN', `Intento de acceso para ${identificador}`);
    return this.http.post<AuthResponse>(`${this.API_URL}/auth/login`, { identificador, password }).pipe(
      tap({
        next: (res) => {
          sessionStorage.setItem('token_linares', res.access_token);
          sessionStorage.setItem('usuario_linares', JSON.stringify(res.usuario));
          this.usuarioActual.set(res.usuario);
          this.log.info('LOGIN', `Acceso concedido: ${res.usuario.nombre} (${res.usuario.rol})`);
        },
        error: () => this.log.error('LOGIN', `Acceso denegado para ${identificador}`)
      })
    );
  }

  logout(): void {
    const nombre = this.usuarioActual()?.nombre || 'usuario';
    sessionStorage.removeItem('token_linares');
    sessionStorage.removeItem('usuario_linares');
    this.usuarioActual.set(null);
    this.log.info('LOGOUT', `Sesión cerrada por ${nombre}`);
  }

  estaAutenticado(): boolean {
    return this.usuarioActual() !== null && !!sessionStorage.getItem('token_linares');
  }

  esAdmin(): boolean {
    return this.usuarioActual()?.rol === 'admin';
  }
}