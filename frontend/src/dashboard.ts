import { DecimalPipe } from '@angular/common';
import { ResearchComponent } from './research';
import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { rangeError, yearRange } from './filters';
import { Subscription } from 'rxjs';
import { Dashboard, Filters, Metadata } from './dashboard-data';
import { TrendChartComponent } from './trend-chart';

@Component({
  selector: 'app-root',
  imports: [DecimalPipe, FormsModule, TrendChartComponent, ResearchComponent],
  templateUrl: './dashboard.html',
})
export class DashboardComponent {
  private readonly http = inject(HttpClient);
  private request?: Subscription;

  protected readonly metadata = signal<Metadata | null>(null);
  protected readonly dashboard = signal<Dashboard | null>(null);
  protected readonly loading = signal(true);
  protected readonly error = signal('');
  protected readonly validationError = signal('');
  protected readonly years = computed(() => {
    const meta = this.metadata();
    return meta
      ? Array.from({ length: meta.yearMax - meta.yearMin + 1 }, (_, i) => meta.yearMin + i)
      : [];
  });

  protected startYear = 1970;
  protected endYear = 2017;
  protected region = '';
  private applied?: Filters;

  constructor() {
    inject(DestroyRef).onDestroy(() => this.request?.unsubscribe());
    this.loadMetadata();
  }

  protected applyFilters(): void {
    const error = rangeError(this.startYear, this.endYear);
    if (error) {
      this.validationError.set(error);
      return;
    }

    this.validationError.set('');
    this.loadDashboard({
      startYear: this.startYear,
      endYear: this.endYear,
      region: this.region || null,
    });
  }

  protected resetFilters(): void {
    const meta = this.metadata();
    if (meta) {
      this.setDefaults(meta);
      this.applyFilters();
    }
  }

  protected retry(): void {
    if (this.applied) {
      this.loadDashboard(this.applied);
    } else {
      this.loadMetadata();
    }
  }

  protected describeRange(startYear: number, endYear: number): string {
    return yearRange(startYear, endYear);
  }

  private loadMetadata(): void {
    this.beginRequest();
    this.request = this.http.get<Metadata>('/api/metadata').subscribe({
      next: meta => {
        this.metadata.set(meta);
        this.setDefaults(meta);
        this.applyFilters();
      },
      error: (error: HttpErrorResponse) => this.showError(error),
    });
  }

  private loadDashboard(filters: Filters): void {
    this.applied = filters;
    this.beginRequest();

    let params = new HttpParams()
      .set('startYear', filters.startYear)
      .set('endYear', filters.endYear);
    if (filters.region) {
      params = params.set('region', filters.region);
    }

    this.request = this.http.get<Dashboard>('/api/dashboard', { params }).subscribe({
      next: result => {
        this.dashboard.set(result);
        this.loading.set(false);
      },
      error: (error: HttpErrorResponse) => this.showError(error),
    });
  }

  private setDefaults(meta: Metadata): void {
    this.startYear = meta.yearMin;
    this.endYear = meta.yearMax;
    this.region = '';
  }

  private beginRequest(): void {
    this.request?.unsubscribe();
    this.loading.set(true);
    this.error.set('');
  }

  private showError(error: HttpErrorResponse): void {
    const message = error.error?.error;
    this.error.set(typeof message === 'string'
      ? message
      : 'The data service could not be reached. Please try again.');
    this.loading.set(false);
  }
}
