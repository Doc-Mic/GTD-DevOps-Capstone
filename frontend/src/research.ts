import { DecimalPipe } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import type { Comparison, Filters } from './dashboard-data';

type Saved = { id: number; created: string; filters: Filters; datasetLabel: string };
type Score = { count: number; correct: number; accuracy: number | null };
type Evaluation = {
  synthetic: boolean; train: number; classes: number; holdout: number;
  all: Score; paired: Score; incomplete: Score;
  majorityAccuracy: number | null; macroF1: number | null;
};
type Result = { id: number; result: Comparison & { datasetLabel: string; model?: Evaluation } };

@Component({
  selector: 'app-research',
  imports: [DecimalPipe, FormsModule],
  templateUrl: './research.html',
  styleUrl: './research.css',
})
export class ResearchComponent {
  readonly report = input.required<Comparison>();
  private readonly http = inject(HttpClient);
  protected readonly user = signal<string | null>(null);
  protected readonly history = signal<Saved[]>([]);
  protected readonly selected = signal<Result | null>(null);
  protected readonly error = signal('');
  protected readonly busy = signal(false);
  protected readonly expanded = signal(false);
  protected readonly model = signal<Evaluation | null>(null);

  protected evaluate(): void {
    this.start();
    this.http.post<Evaluation>('/api/evaluate', this.report().filters).subscribe({
      next: value => { this.model.set(value); this.busy.set(false); },
      error: e => this.fail(e),
    });
  }
  protected email = '';
  protected password = '';
  protected register = false;

  constructor() {
    this.http.get<{email: string | null}>('/api/session').subscribe({
      next: ({email}) => { this.user.set(email); if (email) this.refresh(); },
      error: () => this.error.set('Session check failed. Reload to try again.'),
    });
  }

  protected authenticate(): void {
    this.start();
    this.http.post<{email: string}>(this.register ? '/api/register' : '/api/login', {
      email: this.email, password: this.password,
    }).subscribe({
      next: ({email}) => {
        this.password = '';
        this.user.set(email);
        this.refresh();
      },
      error: e => this.fail(e),
    });
  }

  protected logout(): void {
    this.start();
    this.http.post('/api/logout', {}).subscribe({
      next: () => {
        this.user.set(null);
        this.selected.set(null);
        this.history.set([]);
        this.password = '';
        this.email = '';
        this.register = false;
        this.busy.set(false);
        this.expanded.set(false);
      },
      error: e => this.fail(e),
    });
  }

  protected save(): void {
    this.start();
    this.http.post<Result>('/api/results', this.report().filters).subscribe({
      next: value => { this.selected.set(value); this.refresh(); },
      error: e => this.fail(e),
    });
  }

  protected open(id: number): void {
    this.start();
    this.http.get<Result>('/api/results/' + id).subscribe({
      next: value => { this.selected.set(value); this.busy.set(false); },
      error: e => this.fail(e),
    });
  }

  private refresh(): void {
    this.start();
    this.http.get<{items: Saved[]}>('/api/results').subscribe({
      next: ({items}) => { this.history.set(items); this.busy.set(false); },
      error: e => this.fail(e),
    });
  }

  private start(): void { this.error.set(''); this.busy.set(true); }
  private fail(e: HttpErrorResponse): void {
    this.busy.set(false);
    if (e.status === 401) {
      this.user.set(null);
      this.selected.set(null);
      this.history.set([]);
    }
    this.error.set(e.error?.error ?? 'Unable to reach the research API.');
  }
}
