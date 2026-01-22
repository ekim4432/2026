# 올리브영 성수 2F 매장 분석 시스템

## 📁 프로젝트 구조

```
oliveyoung_analysis/
├── scripts/              # 분석 스크립트
│   ├── simple_analysis.py          ✅ 실행 가능 (현재 DB 스키마 기반)
│   └── oliveyoung_analysis.py      ❌ 실행 불가 (전체 테이블 필요)
│
├── utils/                # 유틸리티 스크립트
│   ├── check_db_structure.py       DB 전체 구조 확인
│   └── check_table_detail.py       테이블 상세 정보 확인
│
├── docs/                 # 문서
│   ├── README.md                   상세 사용 설명서
│   └── analysis_prompt.md          AI 운영 요약 프롬프트
│
├── reports/              # 생성된 리포트
│   └── oliveyoung_simple_report_2024-08-31.txt
│
└── requirements.txt      # Python 패키지 의존성
```

## 🚀 빠른 시작

### 1. 패키지 설치
```bash
pip install -r requirements.txt
```

### 2. 분석 실행
```bash
# 간단 분석 (현재 실행 가능)
python scripts/simple_analysis.py

# DB 구조 확인
python utils/check_table_detail.py
```

## 📊 데이터베이스 정보

- **서버**: 192.168.49.157:8123
- **데이터베이스**: bda_test
- **테이블**: line_in_out_individual (date, p_cnt)
- **데이터 범위**: 2024-08-06 ~ 2024-08-31

## ⚠️ 중요 사항

현재 데이터베이스에는 제한된 테이블만 존재합니다:
- ✅ `line_in_out_individual` - 날짜별 방문객 수
- ❌ `detected_time` - 성별/연령대 정보 (없음)
- ❌ `zone` - 구역 정보 (없음)
- ❌ `stay` - 체류 정보 (없음)

전체 분석을 위해서는 추가 테이블이 필요합니다.

## 📖 상세 문서

- [상세 사용 설명서](docs/README.md)
- [AI 운영 요약 프롬프트](docs/analysis_prompt.md)

## 📈 생성된 리포트

모든 리포트는 `reports/` 폴더에 저장됩니다.

최신 리포트: [oliveyoung_simple_report_2024-08-31.txt](reports/oliveyoung_simple_report_2024-08-31.txt)
