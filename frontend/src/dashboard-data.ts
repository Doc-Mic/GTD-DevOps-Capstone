export interface Metadata {
  yearMin: number;
  yearMax: number;
  regions: string[];
  missingYears: number[];
  records: number;
}

export interface Filters {
  startYear: number;
  endYear: number;
  region: string | null;
}

export interface Rank {
  label: string;
  count: number;
}

export interface AnnualCount {
  year: number;
  incidents: number | null;
}

export interface Dashboard {
  filters: Filters;
  totals: {
    incidents: number;
    fatalities: number;
    injuries: number;
    unknownFatalities: number;
    unknownInjuries: number;
  };
  trend: AnnualCount[];
  byRegion: Rank[];
  byCountry: Rank[];
}
