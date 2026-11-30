import { ChangeDetectorRef, Component, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import {
  IonHeader, IonToolbar, IonTitle, IonContent, IonCard, IonCardHeader,
  IonCardTitle, IonCardSubtitle, IonCardContent, IonItem, IonInput,
  IonButton, IonBadge, IonSegment, IonSegmentButton, IonLabel,
  IonSpinner, IonButtons, IonText
} from '@ionic/angular';

@Component({
  selector: 'app-home',
  templateUrl: 'home.page.html',
  styleUrls: ['home.page.scss'],
  standalone: true,
  imports: [
    CommonModule, ReactiveFormsModule,
    IonHeader, IonToolbar, IonTitle, IonContent, IonCard, IonCardHeader,
    IonCardTitle, IonCardSubtitle, IonCardContent, IonItem, IonInput,
    IonButton, IonBadge, IonSegment, IonSegmentButton, IonLabel,
    IonSpinner, IonButtons, IonText
  ],
})
export class HomePage {
  private fb = inject(FormBuilder);
  private http = inject(HttpClient);
  private cdr = inject(ChangeDetectorRef);
  private readonly API_URL = 'http://127.0.0.1:8000';

  token: string = sessionStorage.getItem('mobile_token') || '';
  usuario: any = sessionStorage.getItem('mobile_usuario')
    ? JSON.parse(sessionStorage.getItem('mobile_usuario')!)
    : null;

  vista: 'vehiculos' | 'compras' = 'vehiculos';
  cargando = false;
  mensajeError = '';
  mensajeExito = '';

  vehiculos: any[] = [];
  compras: any[] = [];

  loginForm = this.fb.group({
    identificador: ['', [Validators.required, Validators.minLength(4)]],
    password: ['', [Validators.required, Validators.minLength(4)]]
  });

  constructor() {
    if (this.token && this.usuario) {
      this.cargarDatos();
    }
  }

  private getHeaders(): HttpHeaders {
    return new HttpHeaders({ Authorization: `Bearer ${this.token}` });
  }

  ingresar(): void {
    this.mensajeError = '';
    this.mensajeExito = '';

    if (this.loginForm.invalid) {
      this.mensajeError = 'Ingresa tu correo/RUT y contraseña.';
      return;
    }

    this.cargando = true;
    const body = {
      identificador: this.loginForm.value.identificador!.trim(),
      password: this.loginForm.value.password!
    };

    console.info('[MOBILE][LOGIN] Autenticando:', body.identificador);
    this.http.post<any>(`${this.API_URL}/auth/login`, body).subscribe({
      next: (res) => {
        this.cargando = false;
        this.token = res.access_token;
        this.usuario = res.usuario;
        sessionStorage.setItem('mobile_token', this.token);
        sessionStorage.setItem('mobile_usuario', JSON.stringify(this.usuario));
        this.mensajeExito = `Bienvenido/a, ${this.usuario.nombre}`;
        this.cdr.detectChanges();
        this.cargarDatos();
      },
      error: (err) => {
        this.cargando = false;
        console.error('[MOBILE][LOGIN] Error de autenticación');
        this.mensajeError = err?.error?.detail || 'Credenciales incorrectas.';
        this.cdr.detectChanges();
      }
    });
  }

  cargarDatos(): void {
    this.cargando = true;
    this.mensajeError = '';

    this.http.get<any[]>(`${this.API_URL}/vehiculos`, { headers: this.getHeaders() }).subscribe({
      next: (v) => {
        this.vehiculos = v;
        this.cargando = false;
        this.cdr.detectChanges();
      },
      error: () => {
        this.cargando = false;
        this.mensajeError = 'Error al consultar vehículos desde la API.';
        this.cdr.detectChanges();
      }
    });

    this.http.get<any[]>(`${this.API_URL}/compras`, { headers: this.getHeaders() }).subscribe({
      next: (c) => {
        this.compras = c;
        this.cdr.detectChanges();
      },
      error: () => {}
    });
  }

  cambiarVista(ev: any): void {
    this.vista = ev.detail.value;
  }

  descargarPdf(comprobante: any): void {
    this.cargando = true;
    console.info('[MOBILE][PDF] Descargando comprobante:', comprobante.folio);
    this.http.get(`${this.API_URL}/comprobantes/${comprobante.id}/pdf`, {
      headers: this.getHeaders(),
      responseType: 'blob'
    }).subscribe({
      next: (blob) => {
        this.cargando = false;
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `comprobante_${comprobante.folio || comprobante.id}.pdf`;
        a.click();
        window.URL.revokeObjectURL(url);
        this.cdr.detectChanges();
      },
      error: () => {
        this.cargando = false;
        this.mensajeError = 'No se pudo descargar el PDF.';
        this.cdr.detectChanges();
      }
    });
  }

  cerrarSesion(): void {
    this.token = '';
    this.usuario = null;
    this.vehiculos = [];
    this.compras = [];
    this.mensajeError = '';
    this.mensajeExito = '';
    sessionStorage.removeItem('mobile_token');
    sessionStorage.removeItem('mobile_usuario');
  }
}