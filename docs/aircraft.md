# Aircraft codes and cabin groups · 机型代码与客舱分类

AirAtlas uses [ICAO Doc 8643](https://www.icao.int/operational-safety/doc-8643-aircraft-type-designators) designators for aircraft. The local [type table](../src/domain/aircraft.ts) covers common passenger aircraft. Service eligibility is checked separately during ingestion. For example, `B77L` can identify both a 777-200LR and a freighter in [FAA Order JO 7360.1K, Appendix A](https://www.faa.gov/documentLibrary/media/Order/FAA_Order_JO_7360.1K_Aircraft_Type_Designators.pdf).

页面用 ICAO 机型代码呈现航班。客运与货运的判定在数据导入环节完成。客机与货机有时共用机型代码，仅凭机型无法区分是否为定期客运。

| Group | AirAtlas reporting convention | 统计口径 |
| --- | --- | --- |
| `wide` | Twin-aisle passenger jets, including the A350 and 767 | 双通道喷气客机，含 A350、767 等 |
| `narrow` | Single-aisle passenger jets, including regional jets such as the CRJ, E-Jet and C909 | 单通道喷气客机，含 CRJ、E-Jet、C909 等支线喷气机 |
| `other` | Known propeller aircraft, including turboprops and piston aircraft | 已识别的螺旋桨飞机，含涡桨及活塞式飞机 |
| `unknown` | Insufficient evidence for any group | 机型或类别信息不足 |

These are project-specific reporting groups. The [ICAO IFSET aircraft table](https://ifset.icao.int/Home/GetAircraftMap) lists regional jets separately. AirAtlas includes those with single-aisle cabins in `narrow`. Airline marketing names, range, seat count and wake turbulence category do not determine the group. For example, the long-range [A321XLR](https://www.aircraft.airbus.com/en/aircraft/a320-family/a321neo) remains single-aisle.

这些分组用于本项目统计。按起飞班次计数，同一个航班号在一周内换机型时按各天记录分别统计。资料只确认属于某个机型家族时，允许来源明确提供类别并保留空白机型代码。例如，仅公布 A330 时可注明宽体，不能自行选填 A332 或 A333。未知类别保留在总数内。

## Resolving equipment labels · 机型名称转换

- `toIcaoType(label)` accepts known ICAO designators, selected IATA equipment codes and specific model labels. For example, `77W` and `Boeing 777-300ER` give `B77W`. The conversion keeps series and engine-family distinctions. Compare 737-800 (`B738`) with 737 MAX 8 (`B38M`).
- An incomplete family name such as `Boeing 737`, `A330` or `Embraer 175` yields an empty string. The exact ICAO code `B737` specifically denotes the 737-700. The E175 needs the wing version to distinguish `E75L` from `E75S`. See the [Stuttgart Airport IATA and ICAO equipment table, page 18](https://website.stuttgart-airport.com/media/qvhpc3bf/250625-entgeltordnung-aviation-2025-flughafen-stuttgart.pdf#page=18).
- `aircraftName(code)` keeps an unsupported input visible and `aircraftBody(code)` returns `unknown` for it. A separate, explicit source annotation may establish the cabin group when the exact type is unavailable.
- 中国商飞 ARJ21 的商品名已改为 C909，使用 `AJ27`。C919 使用 `C919`。参见[中国商飞更名说明](https://english.comac.cc/news/latest/202411/20/t20241120_7396558.shtml)和[中国向 ICAO 提交的 ARJ21-700 资料](https://www.icao.int/sites/default/files/APAC/Meetings/2023/2023%20AOP%20SG7/3-Working%20Papers/AOP-SG7-WP17-THE-AIRPORT-CHARACRISTICS-AND-OPERATION-OF-ARJ21-700.pdf)。

## Maintenance · 维护

For new types check the ICAO page and current [FAA publications](https://www.faa.gov/air_traffic/publications/index.cfm). Cross-check schedule aliases against equipment references such as [ICAO IFSET](https://ifset.icao.int/Home/GetAircraftMap), [Aviation Codes](https://www.avcodes.co.uk/acrtypes.asp), and [Aviation Geeks](https://www.aviation-geeks.com/aircraft/codes). Codes in some reservation systems can refer to a broader group. A source-specific ambiguity should be resolved by its importer or kept as missing.

Add a row and an example in [the tests](../tests/aircraft.test.ts), then run `npm test -- tests/aircraft.test.ts`. The table rejects conflicting aliases. No external API is used to resolve a type in the browser.
