<?php
declare(strict_types=1);

namespace Capstone;

use InvalidArgumentException;

final class Analysis
{
    /** @return array{startYear:int,endYear:int,region:string} */
    public static function filters(array $input): array
    {
        $filters = [];
        foreach (['startYear', 'endYear'] as $key) {
            $value = $input[$key] ?? null;
            if ((!is_string($value) && !is_int($value)) || !preg_match('/^[1-9][0-9]{3}$/D', (string) $value)) {
                throw new InvalidArgumentException('Provide a four-digit start and end year.');
            }
            $filters[$key] = (int) $value;
        }
        if ($filters['startYear'] > $filters['endYear']) {
            throw new InvalidArgumentException('Start year must not exceed end year.');
        }
        $region = $input['region'] ?? '';
        if (!is_string($region) || strlen($region) > 120) {
            throw new InvalidArgumentException('Invalid region.');
        }
        return $filters + ['region' => trim($region)];
    }

    /** Quantify the recorded fatalities excluded by requiring both casualty fields. */
    public static function compare(array $dashboard): array
    {
        $all = $dashboard['totals']['fatalities'];
        $paired = $dashboard['paired']['fatalities'];
        return [
            'filters' => $dashboard['filters'],
            'incidents' => $dashboard['totals']['incidents'],
            'pairedIncidents' => $dashboard['paired']['incidents'],
            'reportedDeaths' => $all,
            'pairedDeaths' => $paired,
            'excludedDeaths' => $all - $paired,
            'excludedPercent' => $all > 0 ? round(100 * ($all - $paired) / $all, 2) : null,
        ];
    }
}
