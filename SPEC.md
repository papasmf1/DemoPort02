# 미국 ETF 기반 투자 백테스트 사이트 — 공유 스펙

프로젝트 루트: /Users/jdkim/etf-backtest

## 역할 분담
- haiku-crawler (Haiku 5.5): 데이터 수집 → `data/` 에 저장. 사이트 코드는 건드리지 않음.
- codex-builder (Codex): 백테스트 웹사이트 → `site/` 에 생성. 데이터 수집 스크립트는 건드리지 않음.
- sonnet-verifier (Sonnet 5.6): `site/` 와 `data/` 를 검증 → `reports/` 에 리포트 작성. 사이트 코드를 직접 고치지 않음.
- 최종 승인: 사용자 (메인 창에서 승인)

## 1. 데이터 (`data/`)
- 기간: 2000-01-01 ~ 2026-12-31 (현재 시점에 제공 가능한 마지막 거래일까지)
- 대상 종목/ETF:
  - ETF: SPY, QQQ, DIA, IWM, VTI, VOO, EFA, EEM, VNQ, GLD, TLT, IEF, AGG, BND, SCHD, VYM, XLK, XLF, XLE, XLV, XLY, XLP, XLI, XLU, XLB
  - 개별 주식: AAPL, MSFT, AMZN, GOOGL, NVDA, META, BRK-B, JPM, JNJ, XOM
  - 일부 종목은 2000년 이전 상장 또는 데이터 없음 → 가능한 가장 이른 날짜부터 저장하고 manifest에 기록
- 파일 형식: `data/<TICKER>.csv`, 헤더 고정:
  `Date,Open,High,Low,Close,AdjClose,Volume`
  - Date: YYYY-MM-DD, 오름차순, 중복 없음
  - AdjClose: 배당/분할 조정 종가 (백테스트 기준 가격)
- `data/manifest.json`: 종목별 {rows, first_date, last_date, source, fetched_at, errors}
- 출처: yfinance 권장 (`auto_adjust=False`), 실패 시 대체 출처를 manifest에 명시

## 2. 웹사이트 (`site/`)
- 정적 사이트: `site/index.html`, `site/app.js`, `site/style.css`
- 서버 없이 열려야 함 → 데이터는 빌드 스크립트 `scripts/build_data.py` 가 `site/data.js` (window.PRICE_DATA = {...}) 로 변환해 로드 (fetch/CSV 직접 로드 금지)
- 외부 CDN 의존 없이 동작 (차트는 SVG 또는 Canvas 직접 구현)
- 언어: 한국어 UI
- 기능:
  1. 종목/ETF 선택 및 비중(%) 설정, 프리셋 (예: 60/40 VTI+BND, S&P500 단일, 나스닥100 단일)
  2. 기간 설정 (시작일/종료일), 초기 투자금, 월 적립금(선택), 리밸런싱 주기 (없음/월/분기/연)
  3. 벤치마크 비교 (기본 SPY)
  4. 결과 지표: 총수익률, CAGR, 연간 변동성, 샤프지수(무위험수익률 0 가정), 최대낙폭(MDD), 최고/최저 연도 수익률
  5. 자산 가치 곡선 차트 + 연도별 수익률 표
  6. 면책 문구: "과거 데이터 기반 시뮬레이션이며 미래 수익을 보장하지 않습니다. 세금·수수료·환율 미반영."
- 원칙: 룩어헤드 편향 없음 (신호는 과거 데이터만 사용), 결측일은 직전 종가 유지, 수수료/세금은 0으로 두되 설정 가능 항목으로 둘 수 있음

## 3. 검증 (`reports/`)
- 데이터 검증: 스키마, 날짜 정렬/중복, 음수/0 가격, 결측 구간, manifest 일치
- 사이트 검증: 빌드 스크립트 실행, index.html 로드 시 콘솔 에러 없음, 지표 계산 수식 샘플 대조 (수작업 계산과 일치), 리밸런싱/적립 로직 확인
- 결과: `reports/validation-report.md` (PASS/FAIL 항목, 재현 명령, 발견 문제 목록)
