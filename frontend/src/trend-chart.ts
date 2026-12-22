import { DecimalPipe } from '@angular/common';
import { Component, computed, input } from '@angular/core';
import { AnnualCount } from './dashboard-data';

@Component({
  selector: 'app-trend-chart',
  imports: [DecimalPipe],
  templateUrl: './trend-chart.html',
})
export class TrendChartComponent {
  readonly trend = input.required<AnnualCount[]>();
  protected readonly gapYears = computed(() =>
    this.trend().filter(point => point.incidents === null).map(point => point.year)
  );
  protected readonly scale = computed(() => {
    const highest = Math.max(1, ...this.trend().map(point => point.incidents ?? 0));
    const power = 10 ** Math.floor(Math.log10(highest / 4));
    const step = [1, 2, 2.5, 4, 5, 10]
      .map(coefficient => coefficient * power)
      .find(candidate => candidate >= highest / 4 && Number.isInteger(candidate)) ?? 1;

    return {
      max: step * 4,
      ticks: Array.from({ length: 5 }, (_, i) => (4 - i) * step),
    };
  });
  protected readonly yearLabels = computed(() => {
    const points = this.trend();
    if (points.length <= 3) {
      return points.map((point, index) => ({
        ...point,
        position: ((index + 0.5) / points.length) * 100,
        secondary: false,
      }));
    }

    const lastIndex = points.length - 1;
    return [0, 1, 2, 3, 4]
      .map(part => Math.round(lastIndex * part / 4))
      .filter((index, part, indexes) => indexes.indexOf(index) === part)
      .map(index => ({
        ...points[index],
        position: index / lastIndex * 100,
        secondary: index !== 0 && index !== lastIndex && index !== Math.round(lastIndex / 2),
      }));
  });
}
