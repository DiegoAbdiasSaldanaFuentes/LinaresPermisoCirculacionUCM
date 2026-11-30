import { Component, inject } from '@angular/core';
import { AlertService } from '../../services/alert';

@Component({
  selector: 'app-alert-banner',
  standalone: true,
  imports: [],
  templateUrl: './alert-banner.html',
  styleUrl: './alert-banner.css'
})
export class AlertBanner {
  alert = inject(AlertService);
}