import { Component, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { NavbarComponent } from './components/navbar/navbar';
import { Footer } from './components/footer/footer';
import { LoadingOverlay } from './components/loading-overlay/loading-overlay';
import { AlertBanner } from './components/alert-banner/alert-banner';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, NavbarComponent, Footer, LoadingOverlay, AlertBanner],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  protected readonly title = signal('municipalidad-linares');
}