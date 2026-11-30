import { Component, inject } from '@angular/core';
import { LoadingService } from '../../services/loading';

@Component({
  selector: 'app-loading-overlay',
  standalone: true,
  imports: [],
  templateUrl: './loading-overlay.html',
  styleUrl: './loading-overlay.css'
})
export class LoadingOverlay {
  loading = inject(LoadingService);
}