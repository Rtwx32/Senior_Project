-- Shop rents come from REGA only (decision Nov 2026; the Aqar scrape A5 was dropped).
-- pilot/build_rent.py adds neighbour estimates for districts with too few REGA contracts: the median of
-- at least 2 neighbouring districts, stored in district_rent with a source containing 'neighbour'.
-- The overview view now tells the three rent sources apart.
create or replace view v_district_overview with (security_invoker = true) as
select s.*,
       coalesce(r.rent_sar_m2_year, c.rent_sar_m2_year)            as rent_sar_m2_year,
       case when r.name is null then 'تقدير: متوسط جدة'
            when r.source like '%neighbour%' then 'تقدير: الأحياء المجاورة (REGA)'
            else 'REGA (الحي)' end                                   as rent_source
from district_scores s
left join district_rent r on r.name = s.name
cross join (select rent_sar_m2_year from district_rent where name = '__CITY__') c;
