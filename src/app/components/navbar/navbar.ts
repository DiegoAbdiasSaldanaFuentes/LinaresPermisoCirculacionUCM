import { Component, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive } from '@angular/router';
import { AuthService } from '../../services/auth';
import { AlertService } from '../../services/alert';

@Component({
  selector: 'app-navbar',
  standalone: true,
  imports: [RouterLink, RouterLinkActive],
  templateUrl: './navbar.html'
})
export class NavbarComponent {
  auth = inject(AuthService);
  private router = inject(Router);
  private alert = inject(AlertService);

  menuAbierto = false;

  toggleMenu(): void {
    this.menuAbierto = !this.menuAbierto;
  }

  cerrarSesion(): void {
    this.auth.logout();
    this.menuAbierto = false;
    this.alert.info('Sesión cerrada correctamente.');
    this.router.navigate(['/login']);
  }
}