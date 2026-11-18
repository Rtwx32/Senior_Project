-- A café can be several types at once (team decision, Nov 2026; pilot/12_cafe_types.py column `types`):
-- e.g. 'درايف ثرو + جلسات/عائلي'. 'بدون صفة خاصة' = Google lists its services and none of the four types applies;
-- 'غير معروف' = no Google details and nothing in the name. The flags is_drive / is_quick / is_study / is_seating
-- hold the same information per type; cafe_type keeps the older single type.
alter table cafes add column if not exists cafe_types text;

-- Types inferred by pilot/21_type_inference.py for Google cafés without declared services, only where held-out
-- precision >= 0.80 (currently seating/family only), e.g. 'جلسات/عائلي (متوقع)'. Kept apart from declared types.
alter table cafes add column if not exists cafe_types_inferred text;
