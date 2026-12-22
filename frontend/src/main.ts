import { provideHttpClient } from '@angular/common/http';
import { bootstrapApplication } from '@angular/platform-browser';
import { DashboardComponent } from './dashboard';

bootstrapApplication(DashboardComponent, { providers: [provideHttpClient()] }).catch(console.error);
