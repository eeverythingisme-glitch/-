#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
아웃리거 위치 최적화 및 피난안전층 검증 프로그램
Outrigger Position Optimization & Evacuation Safety Layer Verification Program

우선순위:
1순위: 아웃리거 위치 최적화 (구조 설계)
2순위: 피난안전층 기준 충족 (법규)

전제: 아웃리거 설치층 = 피난안전층
검증: 건물의 모든 층이 어떤 피난층(아웃리거)으로부터 ±30층 이내에 위치

Route 1: 정적 횡하중 (범위 탐색) - 이중 아웃리거
Route 2: 표준기준 CTBUH (0.75H/0.50H) - 이중 아웃리거
Route 3: 국내 최신 연구 (비율 조건 탐색) - 이중 아웃리거
Route 4: 지진+풍하중 CEDO (0.73H/0.48H) - 이중 아웃리거
Route 5: 삼중 아웃리거 (0.75H/0.50H/0.28H) - 삼중 아웃리거
"""

import math
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Optional


@dataclass
class OutriggerResult:
    """아웃리거 배치 결과"""
    route_name: str
    outrigger_type: str  # '이중' 또는 '삼중'
    positions: List[Dict[str, float]]  # [{'label': '상부', 'height': m, 'floor': f, 'ratio': r}, ...]
    evacuation_check: str
    evacuation_details: str
    compliance_score: float
    uncovered_floors: List[int]


class OutriggerOptimizer:
    """아웃리거 최적화 엔진"""

    def __init__(self, num_floors: int, floor_height: float):
        self.num_floors = num_floors
        self.floor_height = floor_height
        self.building_height = num_floors * floor_height

    def height_to_floor(self, height: float) -> float:
        """높이(m)를 층수로 변환"""
        return height / self.floor_height

    def ratio_to_height(self, ratio: float) -> float:
        """비율을 높이로 변환"""
        return self.building_height * ratio

    def verify_evacuation_safety(self, *outrigger_floors: float) -> Tuple[str, int, float, List[int]]:
        """
        피난안전층 기준 검증 (이중/삼중 공용)

        전제: 아웃리거 위치 = 피난안전층 위치
        검증: 건물의 모든 층(0~num_floors)이
             어떤 피난층(아웃리거)으로부터 ±30층 범위 내에 있는가?

        Args:
            *outrigger_floors: 아웃리거 층수 (2개 또는 3개)
        """
        # 아웃리거를 피난층으로 간주
        evacuation_floors = sorted(set(round(f) for f in outrigger_floors))

        # 건물의 모든 층 검증
        uncovered_floors = []
        covered_floors = 0

        for floor in range(0, self.num_floors + 1):
            # 이 층이 어떤 피난층으로부터 ±30층 이내인가?
            is_covered = any(abs(floor - evac_floor) <= 30 for evac_floor in evacuation_floors)

            if is_covered:
                covered_floors += 1
            else:
                uncovered_floors.append(floor)

        # 적합도 점수
        total_floors = self.num_floors + 1
        compliance_score = (covered_floors / total_floors) * 100

        # 판정
        if not uncovered_floors:
            verdict = "✅ 적합"
        else:
            verdict = f"⚠️ 부적합 ({len(uncovered_floors)}개 층 미달)"

        return verdict, covered_floors, compliance_score, uncovered_floors

    def format_evacuation_details(self, positions: List[Dict[str, float]],
                                  covered_count: int, uncovered_floors: List[int]) -> str:
        """피난안전층 검증 상세 결과 포맷 (이중/삼중 공용)"""
        total_floors = self.num_floors + 1
        details = "\n"
        details += "  📍 아웃리거(피난층) 설치 위치:\n"
        for pos in positions:
            details += f"     - {pos['label']}: {pos['floor']:.1f}층 ({pos['height']:.1f}m, {pos['ratio']:.2f}H)\n"
        details += f"\n  🔍 피난안전층 검증:\n"
        details += f"     - 검증 기준: 모든 층이 어떤 피난층으로부터 ±30층 이내에 위치\n"
        details += f"     - 커버된 층: {covered_count}/{total_floors}층\n"

        if uncovered_floors:
            details += f"     - 미달 층: {len(uncovered_floors)}개 층\n"
            min_uncovered = min(uncovered_floors)
            max_uncovered = max(uncovered_floors)
            details += f"       (주로 {min_uncovered}~{max_uncovered}층 범위)\n"
        else:
            details += f"     - 미달 층: 없음 ✓\n"

        return details

    def _make_positions(self, ratios: List[float], labels: List[str]) -> List[Dict[str, float]]:
        """비율 리스트로부터 위치 정보 딕셔너리 리스트 생성"""
        positions = []
        for ratio, label in zip(ratios, labels):
            height = self.ratio_to_height(ratio)
            floor = self.height_to_floor(height)
            positions.append({
                'label': label,
                'height': height,
                'floor': floor,
                'ratio': ratio
            })
        return positions

    def _make_result(self, route_name: str, outrigger_type: str,
                     ratios: List[float], labels: List[str]) -> OutriggerResult:
        """공용 결과 생성 헬퍼"""
        positions = self._make_positions(ratios, labels)
        floors = [pos['floor'] for pos in positions]
        verdict, covered, score, uncovered = self.verify_evacuation_safety(*floors)
        details = self.format_evacuation_details(positions, covered, uncovered)

        return OutriggerResult(
            route_name=route_name,
            outrigger_type=outrigger_type,
            positions=positions,
            evacuation_check=verdict,
            evacuation_details=details,
            compliance_score=score,
            uncovered_floors=uncovered
        )

    def calculate_single_outrigger(self) -> Tuple[float, float]:
        """단일 아웃리거 계산"""
        position_height = self.ratio_to_height(0.68)
        position_floor = self.height_to_floor(position_height)
        return position_height, position_floor

    def calculate_route1(self) -> OutriggerResult:
        """Route 1: 정적 횡하중 (범위 탐색 - 최적값 선택) - 이중"""
        best_result = None
        best_score = -1
        best_gap = float('inf')

        for upper_ratio in [round(x * 0.01, 2) for x in range(70, 81)]:
            for lower_ratio in [round(x * 0.01, 2) for x in range(40, 71)]:
                positions = self._make_positions([upper_ratio, lower_ratio], ['상부', '하부'])
                floors = [p['floor'] for p in positions]
                verdict, covered, score, uncovered = self.verify_evacuation_safety(*floors)
                gap = len(uncovered)

                if score > best_score or (score == best_score and gap < best_gap):
                    best_score = score
                    best_gap = gap
                    details = self.format_evacuation_details(positions, covered, uncovered)
                    best_result = OutriggerResult(
                        route_name='Route 1 (정적 횡하중)',
                        outrigger_type='이중',
                        positions=positions,
                        evacuation_check=verdict,
                        evacuation_details=details,
                        compliance_score=score,
                        uncovered_floors=uncovered
                    )

        return best_result

    def calculate_route2(self) -> OutriggerResult:
        """Route 2: 표준기준 (CTBUH) - 이중"""
        return self._make_result('Route 2 (표준기준/CTBUH)', '이중',
                                 [0.75, 0.50], ['상부', '하부'])

    def calculate_route3(self) -> OutriggerResult:
        """Route 3: 국내 최신 연구 (범위 탐색 + 비율 조건) - 이중"""
        best_result = None
        best_score = -1
        best_gap = float('inf')

        for upper_ratio in [round(x * 0.01, 2) for x in range(75, 81)]:
            lower_ratio_min = max(upper_ratio / 1.6, 0.45)
            lower_ratio_max = min(upper_ratio / 1.5, 0.65)

            for lower_ratio in [round(x * 0.01, 2) for x in range(int(lower_ratio_min * 100), int(lower_ratio_max * 100) + 1)]:
                positions = self._make_positions([upper_ratio, lower_ratio], ['상부', '하부'])
                floors = [p['floor'] for p in positions]
                verdict, covered, score, uncovered = self.verify_evacuation_safety(*floors)
                gap = len(uncovered)

                if score > best_score or (score == best_score and gap < best_gap):
                    best_score = score
                    best_gap = gap
                    details = self.format_evacuation_details(positions, covered, uncovered)
                    best_result = OutriggerResult(
                        route_name='Route 3 (국내 최신 연구)',
                        outrigger_type='이중',
                        positions=positions,
                        evacuation_check=verdict,
                        evacuation_details=details,
                        compliance_score=score,
                        uncovered_floors=uncovered
                    )

        return best_result

    def calculate_route4(self) -> OutriggerResult:
        """Route 4: 지진+풍하중 (CEDO 시스템) - 이중"""
        return self._make_result('Route 4 (지진+풍/CEDO)', '이중',
                                 [0.73, 0.48], ['상부', '하부'])

    def calculate_route5(self) -> OutriggerResult:
        """Route 5: 삼중 아웃리거 (0.75H / 0.50H / 0.28H) - 삼중"""
        return self._make_result('Route 5 (삼중 아웃리거)', '삼중',
                                 [0.75, 0.50, 0.28], ['상부', '중부', '하부'])

    def run_all_routes(self) -> List[OutriggerResult]:
        """모든 루트 계산 실행 (이중 4개 + 삼중 1개)"""
        results = [
            self.calculate_route1(),
            self.calculate_route2(),
            self.calculate_route3(),
            self.calculate_route4(),
            self.calculate_route5(),
        ]
        return results


def print_results(num_floors: int, floor_height: float, results: List[OutriggerResult], single_floor: float):
    """결과 출력"""
    print("\n" + "="*80)
    print("🏢 아웃리거 위치 최적화 & 피난안전층 검증")
    print("="*80)

    print(f"\n📋 입력값:")
    print(f"   - 건물 층수: {num_floors}층")
    print(f"   - 층고: {floor_height}m")
    print(f"   - 건물 높이: {num_floors * floor_height}m")

    # 단일 아웃리거
    print(f"\n" + "─"*80)
    print(f"[단일 아웃리거]")
    print(f"─"*80)
    print(f"  위치: 0.68H = {single_floor:.1f}층")
    print(f"  (피난안전층 검증 제외)")

    # 이중 아웃리거
    dual_results = [r for r in results if r.outrigger_type == '이중']
    print(f"\n" + "─"*80)
    print(f"[이중 아웃리거 - {len(dual_results)}가지 루트]")
    print(f"─"*80)

    for result in dual_results:
        print(f"\n🔹 {result.route_name}")
        for pos in result.positions:
            print(f"   {pos['label']} 위치: {pos['height']:.1f}m ({pos['floor']:.1f}층, {pos['ratio']:.2f}H)")
        if len(result.positions) >= 2:
            print(f"   비율: {result.positions[0]['height'] / result.positions[-1]['height']:.2f}배")
        print(f"\n   🔍 피난안전층 검증:")
        print(result.evacuation_details)
        print(f"   📊 적합도: {result.compliance_score:.1f}% {result.evacuation_check}")

    # 삼중 아웃리거
    triple_results = [r for r in results if r.outrigger_type == '삼중']
    if triple_results:
        print(f"\n" + "─"*80)
        print(f"[삼중 아웃리거 - {len(triple_results)}가지 루트]")
        print(f"─"*80)

        for result in triple_results:
            print(f"\n🔹 {result.route_name}")
            for pos in result.positions:
                print(f"   {pos['label']} 위치: {pos['height']:.1f}m ({pos['floor']:.1f}층, {pos['ratio']:.2f}H)")
            print(f"   상부/하부 비율: {result.positions[0]['height'] / result.positions[-1]['height']:.2f}배")
            print(f"   상부/중부 비율: {result.positions[0]['height'] / result.positions[1]['height']:.2f}배")
            print(f"\n   🔍 피난안전층 검증:")
            print(result.evacuation_details)
            print(f"   📊 적합도: {result.compliance_score:.1f}% {result.evacuation_check}")

    # 최적 루트 선택 로직
    print(f"\n" + "="*80)
    print(f"🎯 최종 권장 루트")
    print(f"="*80)

    # 1순위: 적합도 100% 중 이중 아웃리거 우선 (경제성)
    perfect_dual = [r for r in dual_results if r.compliance_score == 100.0]
    perfect_triple = [r for r in triple_results if r.compliance_score == 100.0]

    if perfect_dual:
        best_result = perfect_dual[0]
        print(f"  ✅ 이중 아웃리거로 100% 적합 달성")
    elif perfect_triple:
        best_result = perfect_triple[0]
        print(f"  ✅ 삼중 아웃리거로 100% 적합 달성")
        print(f"  💡 참고: 이중 아웃리거로는 100% 불가 → 삼중 필요")
    else:
        best_result = max(results, key=lambda r: r.compliance_score)
        print(f"  ⚠️  완벽한 루트 없음 - 가장 적합도 높은 루트 선택")

    print(f"\n  선택된 루트: {best_result.route_name} ({best_result.outrigger_type})")
    print(f"  적합도: {best_result.compliance_score:.1f}%")
    print(f"\n  ✅ 추천 아웃리거 배치:")
    for pos in best_result.positions:
        print(f"     - {pos['label']}: {pos['floor']:.1f}층 ({pos['height']:.1f}m, {pos['ratio']:.2f}H)")
    print(f"\n  📌 피난안전층 충족 현황:")
    if best_result.compliance_score == 100:
        print(f"     모든 층이 피난층으로부터 ±30층 이내 ✓")
    else:
        print(f"     미충족 층: {len(best_result.uncovered_floors)}층")
        if len(best_result.uncovered_floors) <= 10:
            print(f"     {best_result.uncovered_floors}")
        else:
            min_u = min(best_result.uncovered_floors)
            max_u = max(best_result.uncovered_floors)
            print(f"     {min_u}~{max_u}층 범위에서 미달")

    # 이중 vs 삼중 비교 요약 (이중이 부적합일 때만)
    if not perfect_dual and perfect_triple:
        best_dual = max(dual_results, key=lambda r: r.compliance_score)
        print(f"\n  📊 이중 vs 삼중 비교:")
        print(f"     - 이중 최선 ({best_dual.route_name}): {best_dual.compliance_score:.1f}%")
        print(f"     - 삼중 ({best_result.route_name}): {best_result.compliance_score:.1f}%")
        print(f"     → 삼중 아웃리거 적용 시 피난안전층 완전 충족")

    print(f"\n" + "="*80 + "\n")


def main():
    """메인 함수"""
    print("\n🏗️  아웃리거 최적화 프로그램 (이중 + 삼중)\n")

    try:
        num_floors = int(input("건물 층수를 입력하세요 (예: 50, 75, 100): "))
        floor_height = float(input("층고를 입력하세요 (예: 3, 4, 3.5): "))

        if num_floors <= 0 or floor_height <= 0:
            print("❌ 유효한 값을 입력하세요.")
            return

        # 최적화 실행
        optimizer = OutriggerOptimizer(num_floors, floor_height)

        # 단일 아웃리거
        _, single_floor = optimizer.calculate_single_outrigger()

        # 이중 4가지 + 삼중 1가지 루트
        results = optimizer.run_all_routes()

        # 결과 출력
        print_results(num_floors, floor_height, results, single_floor)

    except ValueError:
        print("❌ 숫자를 입력하세요.")
    except Exception as e:
        print(f"❌ 오류 발생: {e}")


if __name__ == "__main__":
    main()
