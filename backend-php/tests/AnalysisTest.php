<?php
declare(strict_types=1);

use Capstone\Analysis;
use PHPUnit\Framework\TestCase;

final class AnalysisTest extends TestCase
{
    public function testYearParsing(): void
    {
        self::assertSame(['startYear'=>2000,'endYear'=>2002,'region'=>'North'],
            Analysis::filters(['startYear'=>'2000','endYear'=>2002,'region'=>' North ']));
    }

    public function testEvaluationUsesOnlyServerApprovedFields(): void
    {
        $input = ['startYear'=>1970, 'endYear'=>2017, 'region'=>null, 'model'=>['accuracy'=>1]];
        self::assertSame(['startYear'=>1970, 'endYear'=>2017, 'region'=>''], Analysis::filters($input));
    }

    public function testReversedYears(): void
    {
        $this->expectException(InvalidArgumentException::class);
        Analysis::filters(['startYear'=>2017,'endYear'=>2014]);
    }

    public function testPaperComparison(): void
    {
        $result = Analysis::compare(['filters'=>[], 'totals'=>['incidents'=>181691,'fatalities'=>411868],
            'paired'=>['incidents'=>164817,'fatalities'=>351274]]);
        self::assertSame(60594, $result['excludedDeaths']);
        self::assertSame(14.71, $result['excludedPercent']);
    }

    public function testNoDeathsHasNoPercentage(): void
    {
        $empty = ['incidents'=>0,'fatalities'=>0];
        self::assertNull(Analysis::compare(['filters'=>[], 'totals'=>$empty, 'paired'=>$empty])['excludedPercent']);
    }
}
