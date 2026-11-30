import { Routes } from '@angular/router';
import { InicioComponent } from './pages/inicio/inicio';
import { Login } from './pages/login/login';
import { ConsultaComponent } from './pages/consulta/consulta';
import { PagoComponent } from './pages/pago/pago';
import { ComprobanteComponent } from './pages/comprobante/comprobante';
import { HistorialComponent } from './pages/historial/historial';
import { AdminTarifas } from './pages/admin-tarifas/admin-tarifas';
import { authGuard } from './guards/auth-guard';

export const routes: Routes = [
  { path: '', component: InicioComponent },
  { path: 'login', component: Login },
  { path: 'consulta', component: ConsultaComponent, canActivate: [authGuard] },
  { path: 'pago', component: PagoComponent, canActivate: [authGuard] },
  { path: 'comprobante', component: ComprobanteComponent, canActivate: [authGuard] },
  { path: 'historial', component: HistorialComponent, canActivate: [authGuard] },
  { path: 'admin-tarifas', component: AdminTarifas, canActivate: [authGuard] },
  { path: '**', redirectTo: '' }
];