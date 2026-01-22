# 올리브영 성수 2F 매장 분석 SQL 쿼리 모음

## 데이터베이스 연결 정보
- **Host**: 192.168.49.157
- **Port**: 8123
- **User**: elastic
- **Password**: R30LY9uRR0Vetp7w6Dzl
- **Database**: `oliveyoung-seongsu-2f`

## 분석 기준일
- **날짜**: 2025-01-01

---

## 1. 방문객 분석

### 1-1) 방문객수 (전주 동일 요일 대비)

**목적**: 어제 방문객 수와 전주 동일 요일 대비 증감률 분석

**프롬프트 결과 예시**:
> "어제 방문객은 798명이며, 전주 동일 요일 대비 -55명 감소하여 -6.4% 하락했습니다. 전주 같은 요일(853명) 대비 -55명 방문객이 감소한 것으로 나타났습니다."

**SQL 쿼리**:
```sql
WITH
  10 AS purchase_conversion_threshold_sec,
  purchase_conversion_threshold_sec * 1000 AS purchase_conversion_threshold_ms,

/* 어제 방문객수 + 전주 동일 요일 방문객수 */
visitors AS (
  SELECT
    li.date AS dt,
    uniqExact(li.person_seq) AS visitors
  FROM line_in_out_individual AS li
  INNER JOIN line AS l
    ON li.triggered_line_id = l.id
  WHERE
    li.in_out = 'IN'
    AND li.is_staff = 0
    AND l.entrance = 1
    AND li.date IN ('2025-01-01', toDate('2025-01-01') - 7)
  GROUP BY dt
),

/* 어제 구매자수: counter 존에서 threshold 이상 체류한 사람 */
buyers_yday AS (
  SELECT
    COUNT(DISTINCT person_seq) AS buyers
  FROM (
    SELECT
      zdr.person_seq,
      min(zdr.end_time) AS min_end_time
    FROM zone_dwell_range AS zdr
    INNER JOIN (
      SELECT id
      FROM zone
      WHERE arrayExists(x -> lowerUTF8(x) = lowerUTF8('counter'), keywords)
    ) AS z
      ON zdr.triggered_zone_id = z.id
    WHERE
      toDate(zdr.end_time) = '2025-01-01'
      AND zdr.is_staff = 0
      AND toUnixTimestamp64Milli(zdr.end_time) - toUnixTimestamp64Milli(zdr.start_time) >= purchase_conversion_threshold_ms
    GROUP BY
      zdr.person_seq
  )
)

SELECT
  /* 방문객 */
  maxIf(visitors, dt = '2025-01-01') AS visitors_today,
  maxIf(visitors, dt = toDate('2025-01-01') - 7) AS visitors_last_week,
  /* 구매자 */
  (SELECT buyers FROM buyers_yday) AS buyers_today,
  /* 구매전환율 = 구매자/방문객 */
  round(buyers_today * 100.0 / nullIf(visitors_today, 0), 2) AS purchase_conversion_rate_pct,
  /* 증감 */
  visitors_today - visitors_last_week AS visitor_diff,
  round((visitors_today - visitors_last_week) * 100.0 / nullIf(visitors_last_week, 0), 2) AS visitor_change_pct
FROM visitors
```

**결과 컬럼**:
- `visitors_today`: 어제 방문객 수
- `visitors_last_week`: 전주 동일 요일 방문객 수
- `buyers_today`: 어제 구매자 수
- `purchase_conversion_rate_pct`: 구매 전환율 (%)
- `visitor_diff`: 방문객 증감 수
- `visitor_change_pct`: 방문객 증감률 (%)

---

### 1-2) 주요 방문층 (성별 및 연령대)

**목적**: 가장 많이 방문한 고객층 파악

**프롬프트 결과 예시**:
> "주요 방문층은 30대 남성이며, 방문 인원은 300명입니다. 어제 가장 많이 방문한 고객층은 "30대 남성"으로 나타났습니다."

**SQL 쿼리**:
```sql
SELECT 
    CASE 
        WHEN dt.gender = '0' THEN '남성'
        WHEN dt.gender = '1' THEN '여성'
        ELSE '알 수 없음'
    END AS gender,
    CASE 
        WHEN dt.age BETWEEN 0 AND 9 THEN '0-9세'
        WHEN dt.age BETWEEN 10 AND 19 THEN '10대'
        WHEN dt.age BETWEEN 20 AND 29 THEN '20대'
        WHEN dt.age BETWEEN 30 AND 39 THEN '30대'
        WHEN dt.age BETWEEN 40 AND 49 THEN '40대'
        WHEN dt.age BETWEEN 50 AND 59 THEN '50대'
        WHEN dt.age >= 60 THEN '60세 이상'
        ELSE '알 수 없음'
    END AS age_group,
    uniqExact(li.person_seq) AS visitor_count
FROM line_in_out_individual li
LEFT JOIN detected_time dt 
    ON li.person_seq = dt.person_seq 
   AND li.date = dt.date
LEFT JOIN line l 
    ON li.triggered_line_id = l.id
WHERE
    li.date = '2025-01-01'
    AND li.is_staff = 0
    AND l.entrance = 1
    AND li.in_out = 'IN'
GROUP BY
    gender, age_group
ORDER BY
    visitor_count DESC
LIMIT 1
```

**결과 컬럼**:
- `gender`: 성별 (남성/여성)
- `age_group`: 연령대 (10대, 20대, 30대, ...)
- `visitor_count`: 방문객 수

---

### 1-3) 피크 시간

**목적**: 시간대별 방문객이 가장 많은 시간 파악

**프롬프트 결과 예시**:
> "피크시간은 20시이며, 해당 시간대 방문객 수는 82명입니다. 20시에 방문객이 가장 많았습니다."

**SQL 쿼리**:
```sql
SELECT 
    toHour(dt.person_first_detected) as hour,
    uniqExact(li.person_seq) AS visitor_count
FROM line_in_out_individual li
LEFT JOIN detected_time dt 
    ON li.person_seq = dt.person_seq 
   AND li.date = dt.date
LEFT JOIN line l 
    ON li.triggered_line_id = l.id
WHERE
    li.date = '2025-01-01'
    AND li.is_staff = 0
    AND l.entrance = 1
    AND li.in_out = 'IN'
GROUP BY
    hour
ORDER BY
    visitor_count DESC
LIMIT 1
```

**결과 컬럼**:
- `hour`: 시간 (0-23)
- `visitor_count`: 해당 시간대 방문객 수

---

## 2. 관심도 분석

### 2-1) 방문수가 가장 많은 구역

**목적**: 고유 방문객 수가 가장 많은 인기 구역 파악

**프롬프트 결과 예시**:
> "인기 구역은 "아이스크림1"이며, 고유 방문객은 1470명입니다. 가장 많이 방문한 구역은 "아이스크림1"으로 나타났습니다."

**SQL 쿼리**:
```sql
WITH 
  1 AS use_keywords_filter,
  ['vpsZone'] AS filter_keywords

SELECT 
    z.name AS zone_name,
    COUNT(DISTINCT zioi.person_seq) AS unique_visitors,
    COUNT(zioi.person_seq) AS total_visits
FROM zone_in_out_individual AS zioi
JOIN zone AS z 
    ON zioi.triggered_zone_id = z.id
WHERE 
    zioi.in_out = 'IN'
    AND zioi.date = '2025-01-01'
    AND zioi.is_staff = false
    AND (use_keywords_filter = 1 AND hasAny(z.keywords, filter_keywords))
GROUP BY 
    z.name
ORDER BY 
    unique_visitors DESC
LIMIT 1
```

**결과 컬럼**:
- `zone_name`: 구역명
- `unique_visitors`: 고유 방문객 수
- `total_visits`: 총 방문 횟수

---

### 2-2) 관심도가 가장 높은 구역 (3초 이상 체류)

**목적**: 체류 시간 기반 관심도가 가장 높은 구역 파악

**프롬프트 결과 예시**:
> "방문수는 1200명, 머묾수는 800명, 관심도는 66.67% 입니다."

**SQL 쿼리**:
```sql
WITH 
  1 AS use_keywords_filter,
  ['vpsZone'] AS filter_keywords,
  
-- 체류 정보 상세
detailed_zone_stay AS (
    SELECT 
        s.person_seq,
        s.date,
        s.start_time,
        s.end_time,
        z.id AS zone_id,
        z.name,
        (toUnixTimestamp(s.end_time) - toUnixTimestamp(s.start_time)) AS duration
    FROM stay AS s
    ARRAY JOIN arrayEnumerate(s.zone_ids) AS idx
    JOIN zone AS z 
        ON arrayElement(s.zone_ids, idx) = z.id
    WHERE 
        s.date = '2025-01-01'
        AND (use_keywords_filter = 1 AND hasAny(z.keywords, filter_keywords))
        AND is_staff != true
),

-- 3초 이상 체류자 수
stay_duration_info AS (
    SELECT 
        dsz.zone_id,
        dsz.name,
        COUNT(DISTINCT CASE WHEN dsz.duration >= 3 THEN dsz.person_seq END) AS people_count_3sec
    FROM detailed_zone_stay AS dsz
    GROUP BY 
        dsz.zone_id, 
        dsz.name
),

-- 방문자 정보
visitor_info AS (
    SELECT 
        z.id AS zone_id,
        z.name,
        COUNT(DISTINCT zioi.person_seq) AS unique_visitors
    FROM zone_in_out_individual AS zioi
    JOIN zone AS z 
        ON zioi.triggered_zone_id = z.id
    WHERE 
        zioi.in_out = 'IN'
        AND zioi.date = '2025-01-01'
        AND zioi.is_staff = false
        AND (use_keywords_filter = 1 AND hasAny(z.keywords, filter_keywords))
    GROUP BY 
        z.id, 
        z.name
)

SELECT 
    vi.name AS zone_name,
    vi.unique_visitors AS visit_count,
    COALESCE(sdi.people_count_3sec, 0) AS stay_count,
    round(COALESCE(sdi.people_count_3sec, 0) * 100.0 / nullIf(vi.unique_visitors, 0), 2) AS attention_rate_pct
FROM visitor_info vi
LEFT JOIN stay_duration_info sdi 
    ON vi.zone_id = sdi.zone_id
WHERE attention_rate_pct > 0
ORDER BY 
    attention_rate_pct DESC
LIMIT 1
```

**결과 컬럼**:
- `zone_name`: 구역명
- `visit_count`: 방문수 (고유 방문객)
- `stay_count`: 머묾수 (3초 이상 체류)
- `attention_rate_pct`: 관심도 (%)

---

## 쿼리 개선 사항

### 원본 쿼리 대비 개선점

1. **날짜 필터링 개선**
   - `today() - 1` → `'2025-01-01'` (명시적 날짜 지정)
   - 테스트 및 재현성 향상

2. **NULL 처리 개선**
   - `COALESCE()` 함수 추가로 NULL 값 처리
   - 안전한 나눗셈을 위한 `nullIf()` 사용

3. **가독성 개선**
   - CTE(Common Table Expression) 명확한 명명
   - 주석 추가로 각 단계 설명

4. **관심도 쿼리 개선**
   - `WHERE attention_rate_pct > 0` 조건 추가
   - 관심도가 0%인 구역 제외

5. **성별/연령대 표시 개선**
   - CASE 문으로 한글 표시
   - 사용자 친화적 결과 제공

---

## 사용 방법

### Python 스크립트 실행
```bash
cd scripts
python oliveyoung_analysis_refined.py
```

### 직접 ClickHouse 쿼리 실행
```bash
clickhouse-client --host=192.168.49.157 --port=8123 --user=elastic --password=R30LY9uRR0Vetp7w6Dzl --database=oliveyoung-seongsu-2f --query="<SQL 쿼리>"
```

---

## 주의사항

1. **데이터 존재 여부 확인**
   - 2025-01-01 날짜에 데이터가 있는지 확인 필요
   - 데이터가 없으면 결과가 NULL 또는 빈 값으로 반환됨

2. **테이블 스키마 확인**
   - `line_in_out_individual`, `line`, `detected_time`, `zone`, `zone_in_out_individual`, `stay`, `zone_dwell_range` 테이블 존재 확인
   - 컬럼명 및 데이터 타입 확인

3. **키워드 필터**
   - `vpsZone` 키워드가 실제 zone 테이블에 존재하는지 확인
   - 필요시 다른 키워드로 변경 가능

4. **성능 최적화**
   - 대용량 데이터의 경우 인덱스 확인
   - 필요시 쿼리 최적화 고려
