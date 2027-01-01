"""Photographs to show when there is none of the very aircraft or ship.

Each names a file on Wikimedia Commons and was picked by eye. The card says that
the picture is of another. Nothing here depends on Home Assistant.
"""

from __future__ import annotations

from typing import NamedTuple

from .ship_photos import name_key

# ICAO type codes, the model, and the file.
_MODELS: tuple[tuple[str, str, str], ...] = (
    ("C150", "Cessna 150", "Cessna 150M (cropped).jpg"),
    ("C152", "Cessna 152", "G-BRNE-Cessna152.jpg"),
    ("C162", "Cessna 162", "Cessna 162 Skycatcher N5201K 1010.JPG"),
    ("C170", "Cessna 170", "Cessna170B orange.jpg"),
    ("C172", "Cessna 172", "Cessna 172S Skyhawk SP, Private JP6817606.jpg"),
    ("C177", "Cessna 177", "Cessna177BCardinal05.jpg"),
    ("C180", "Cessna 180", "1979 Cessna 180K, C-N- 18053081 N2810K (without the floats) (5031770297).jpg"),
    ("C182", "Cessna 182", "Cessna182t skylane n2231f cotswoldairshow 2010 arp.jpg"),
    ("C185", "Cessna 185", "N914ST Cessna A185(Floats) PAE 11JUL12 (7553419848).jpg"),
    ("C206 T206", "Cessna 206", "Cessna.206h.stationair2.arp.jpg"),
    ("C208", "Cessna 208 Caravan", "Iraqi Air Force Cessna 208 Caravan training mission.jpg"),
    ("C210 T210", "Cessna 210", "1976 Cessna 210L N732GD (5359315231).jpg"),
    ("C310", "Cessna 310", "4X-CCL Rami Mizrahi.jpg"),
    ("C340", "Cessna 340", "Cessna 340A II, Private JP6927036.jpg"),
    ("C414", "Cessna 414", "PH-MZL Cessna 414 Chancellor (EHMZ 1990-08-20).jpg"),
    ("C421", "Cessna 421", "Cessna421B-Landing.jpg"),
    ("P28A P28B", "Piper PA-28", "G-AVRZ Piper PA-28-180 Cherokee C at Northrepps.jpg"),
    ("P28R", "Piper PA-28R Arrow", "Piper PA-28R Arrow PH-SAC at EHLE in 2020.jpg"),
    ("PA32", "Piper PA-32", "Piper.pa32.cherokee.six.g-bxwp.arp.jpg"),
    ("PA34", "Piper PA-34 Seneca", "Piper PA-34 Naples run (cropped).jpg"),
    ("PA44", "Piper PA-44 Seminole", "Piper-pa-44.jpg"),
    ("P46T", "Piper PA-46 Meridian", "Piper PA-46-500TP Malibu Meridian AN1805813.jpg"),
    ("PA18", "Piper PA-18 Super Cub", "VH-BAN Piper PA-18-150 Super Cub (6773146291).jpg"),
    ("PA24", "Piper PA-24 Comanche", "Pa24-N5760P-071126-01-16.jpg"),
    ("PA38", "Piper PA-38 Tomahawk", "G-BLWP (16394415027).jpg"),
    ("J3", "Piper J-3 Cub", "Piper J3C Cub 04.jpg"),
    ("SR20", "Cirrus SR20", "CIRRUS DESIGN CORP SR20 N345BS (2059) (5056614400).jpg"),
    ("SR22 S22T", "Cirrus SR22", "Cirrus SR-22 G3 GTS AN1594917.jpg"),
    ("SF50", "Cirrus Vision Jet", "Cirrus Vision SF50 N124MW cn 0009 (28664083278).jpg"),
    ("BE35", "Beechcraft Bonanza", "Beech Bonanza Takeoff (5517383917).jpg"),
    ("BE58", "Beechcraft Baron", "Beechcraft Baron 58.jpg"),
    ("BE76", "Beechcraft Duchess", "N60244 1978 Beech 76 Duchess.jpg"),
    ("BE9L", "Beechcraft King Air 90", "Tc-90 04l.jpg"),
    ("BE20", "Beechcraft King Air 200", "Royal Air Force King Air B200 Training Aircraft MOD 45153010.jpg"),
    ("M20P M20T", "Mooney M20", "Mooney.m20j.g-muni.arp.jpg"),
    ("DA40", "Diamond DA40", "Diamond DA40 (8736184864).jpg"),
    ("DA42", "Diamond DA42", "OH-DAC Tour de Sky Oulu 20140810 02.JPG"),
    ("DA62", "Diamond DA62", "Diamond Sky, ES-KEN, Diamond DA-62 (36833726330).jpg"),
    ("DV20", "Diamond DA20", "Diamond DA20 (8735090139).jpg"),
    ("AA5", "Grumman American AA-5", "Grumman.aa-5.traveller.g-bezf.arp.jpg"),
    ("RV6", "Van's RV-6", "Van's RV-6 AN1857161.jpg"),
    ("RV7", "Van's RV-7", "Vans.rv-7.g-kels.arp.jpg"),
    ("RV8", "Van's RV-8", "VansRV-8C-GERV02.jpg"),
    ("RV10", "Van's RV-10", "RV-10 inflight.jpg"),
    ("CH7A CH7B", "Citabria", "Citabria 7GCBC.jpg"),
    ("BL8", "Decathlon", "Decathlon FUNB.jpg"),
    ("BEAR", "Bearhawk", "AviPro Bearhawk (N241DK, cn 367) (4-10-2024).jpg"),
    ("CRUZ", "SportCruiser", "Czech Aircraft Works SportCruiser AN1618934.jpg"),
    ("ICON", "Icon A5", "Icon A5 N538BA FDK MD1.jpg"),
    ("EVOL", "Lancair Evolution", "LancairEvolution.jpg"),
    ("PC12", "Pilatus PC-12", "Pilatus PC-12-45, Royal Flying Doctor Service AN0636290.jpg"),
    ("TBM9", "Daher TBM 900", "Daher-Socata TBM 900 Air to Air.jpg"),
    ("P180", "Piaggio P.180 Avanti", "Piaggio P-180 Avanti Rennes 2010 (cropped).jpg"),
    ("T6", "North American T-6 Texan", "AT-6C Texans in flight 1943.jpg"),
    ("P51", "North American P-51 Mustang", "P-51-361.jpg"),
    # Airliners. Seldom needed, except where the number was on another aircraft before.
    ("B712", "Boeing 717",
     "Delta Air Lines Boeing 717-231 N927AT Landing on Runway 22 at Blue Grass Airport in 2025.jpg"),
    ("B737", "Boeing 737-700", "Southwest Boeing 737-700 N235WN BWI MD1.jpg"),
    ("B738", "Boeing 737-800", "United Boeing 737-800 N78509 BWI MD1.jpg"),
    ("B739", "Boeing 737-900", "Delta Boeing 737-900ER N837DN BWI MD1.jpg"),
    ("B38M", "Boeing 737 MAX 8", "Southwest Boeing 737-8 MAX N8847Q BWI MD2.jpg"),
    ("B39M", "Boeing 737 MAX 9", "Alaska Airlines 737 MAX 9 (N913AK).jpg"),
    ("B744", "Boeing 747-400", "Atlas Air Boeing 747-400 N481MC BWI MD21.jpg"),
    ("B748", "Boeing 747-8", "Nippon Cargo Airlines, Boeing 747-8F JA13KZ NRT (23116740523).jpg"),
    ("B752", "Boeing 757-200", "Delta Boeing 757-200 N699DL BWI MD1.jpg"),
    ("B753", "Boeing 757-300", "United Boeing 757-300 N78866 take off from Runway 27 Boston Feb 2025.jpg"),
    ("B763", "Boeing 767-300", "Atlas Air Boeing 767-300ER N662GT BWI MD1.jpg"),
    ("B764", "Boeing 767-400", "Frankfurt Airport United Airlines Boeing 767-424ER N66051 (DSC03294).jpg"),
    ("B772", "Boeing 777-200", "British Airways Boeing 777-200ER G-VIIH IAD VA1.jpg"),
    ("B77L", "Boeing 777 Freighter", "Lufthansa Cargo 777 Cargo Human Care special livery in Frankfurt.jpg"),
    ("B77W", "Boeing 777-300ER", "United Boeing 777-300ER N2136U IAD VA2.jpg"),
    ("B788", "Boeing 787-8", "United Boeing 787-8 N27908 IAD VA2.jpg"),
    ("B789", "Boeing 787-9", "Etihad Boeing 787-9 A6-BNI IAD VA2.jpg"),
    ("B78X", "Boeing 787-10", "Frankfurt Airport United Airlines Boeing 787-10 Dreamliner N14016 (DSC09867).jpg"),
    ("MD11", "McDonnell Douglas MD-11", "Ken H. FDX MD-11 landing R-W16R. (7629188822).jpg"),
    ("A306", "Airbus A300-600", "UPS Airbus A300-600RF N125UP after departing Runway 27 Boston Feb 2025 3.jpg"),
    ("A319", "Airbus A319", "Hamburg Airport easyJet Airbus A319-111 G-EZAO (DSC08652).jpg"),
    ("A320", "Airbus A320", "Iberia a320-200 ec-jsk arp.jpg"),
    ("A20N", "Airbus A320neo", "Frontier Airbus A320neo N362FR BWI MD1.jpg"),
    ("A321", "Airbus A321", "Aerlingus.a321-200.ei-cpe.arp.jpg"),
    ("A21N", "Airbus A321neo", "United Airbus A321neo N54552 landing at San Francisco January 2026.jpg"),
    ("A332", "Airbus A330-200", "Turkish.a330-200.tc-jnd.arp.jpg"),
    ("A333", "Airbus A330-300", "Swiss Airbus A330-300 HB-JHM IAD VA2.jpg"),
    ("A339", "Airbus A330-900neo", "Delta Airlines N402DX A330-900.jpg"),
    ("A343", "Airbus A340-300", "South African Airways A340-300 ZS-SXE.jpg"),
    ("A359", "Airbus A350-900", "Airbus A350-900 (9V-SHF) Singapore airlines in Brisbane (BNE).jpg"),
    ("A35K", "Airbus A350-1000", "Airbus A350-1000 F-WMIL 20.jpg"),
    ("A388", "Airbus A380", "Airbus A380 - 9H-GLOBL from Global Airlines landing at LFBT airport.jpg"),
    ("BCS1", "Airbus A220-100", "N127DU Delta 20210606.jpg"),
    ("BCS3", "Airbus A220-300", "Frankfurt Airport airBaltic Airbus A220-300 YL-ABL (DSC09548).jpg"),
    ("CRJ2", "Bombardier CRJ200", "EW-303PJ CRJ2 Belavia VKO UUWW (33798469955).jpg"),
    ("CRJ7", "Bombardier CRJ700", "SkyWest for United Express - N751SK (8352838614).jpg"),
    ("CRJ9", "Bombardier CRJ900",
     "SkyWest (Delta Connection) Bombardier CRJ-900LR N821SK approaching EWR Airport.jpg"),
    ("E145", "Embraer ERJ-145", "F-GRGF, landing at Schiphol on 2Feb2014 pic27.JPG"),
    ("E170", "Embraer E170", "Embraer 170 (Estonian Air) Aeropuerto Tallinn, Estonia, 2012-08-05, DD 06.jpg"),
    ("E75L E75S", "Embraer E175", "American Eagle Embraer 175.jpg"),
    ("E190", "Embraer E190", "JetBlue - Embraer 190 - N266JB - 2012-07-16.jpg"),
    ("DH8D", "De Havilland Dash 8 Q400", "HorizonAirDash8-Q400N445QX YYJJuly2019.jpg"),
    ("AT76", "ATR 72", "(TWN-Taipei City) Mandarin Airlines ATR 72-600 B-16867 @ RCSS 2026-12-01 - 2.jpg"),
    # Private jets
    ("C25A", "Cessna Citation CJ2", "OO-FLN.JPG"),
    ("C25B", "Cessna Citation CJ3", "Cessna Citation CJ3 N297KH 1.jpg"),
    ("C56X", "Cessna Citation Excel", "Cessna 560XL Citation XLS.jpg"),
    ("C68A", "Cessna Citation Latitude", "Cessna 680A Citation Latitude (N902QS, cn 680A0314) (1-26-2025).jpg"),
    ("C700", "Cessna Citation Longitude", "N336ML (3 Nov 2023).jpg"),
    ("C750", "Cessna Citation X", "N975QS 2002 Cessna 750 C-N 750-0175 Citation X (7039507775).jpg"),
    ("E50P", "Embraer Phenom 100", "Embraer EMB-500 Phenom 100 AN1695056.jpg"),
    ("E55P", "Embraer Phenom 300", "Embraer 505 Phenom 300, Aerojet JP7625910.jpg"),
    ("CL30 CL35", "Bombardier Challenger 300", "Bombardier BD-100-1A10 Challenger 300 AN1704544.jpg"),
    ("CL60", "Bombardier Challenger 600", "OH-WII CL604 pvt (7950005490).jpg"),
    ("GLEX", "Bombardier Global Express", "2010-07-08 BD700 Tyrolean OE-IGS EDDF 03.jpg"),
    ("GLF4", "Gulfstream IV", "G4-1 (Gulfstream).jpg"),
    ("GLF5", "Gulfstream V", "Gulfstream Aerospace G-V Gulfstream V AN0811210.jpg"),
    ("GLF6", "Gulfstream G650", "G-ULFS Gulfstream G650 CVT 05-05-16 (27046023031) (cropped).jpg"),
    ("LJ35", "Learjet 35", "Learjet 35 (8738280921).jpg"),
    ("LJ45", "Learjet 45", "Bombardier Learjet 45 Gama Aviation (GMA) G-ZXZX - MSN 45-005 (5590120278).jpg"),
    ("F2TH", "Dassault Falcon 2000", "20130519190713!2010-07-15 Falcon2000 private N671WM EDDF 01 (cropped).jpg"),
    ("FA7X", "Dassault Falcon 7X", "VQ-BGG@PEK (20170314150921).jpg"),
    ("HDJT", "HondaJet", "HondaJet Ryabtsev.jpg"),
    ("PC24", "Pilatus PC-24", "Pilatus PC-24, P01, HB-VXA (18743050229) (cropped).jpg"),
    ("BE40", "Hawker 400", "N400KP (2845033310) (cropped).jpg"),
    # Helicopters
    ("R22", "Robinson R22", "R22 N4044D (cropped).jpg"),
    ("R44", "Robinson R44", "Robinson R44 II (cropped).jpg"),
    ("R66", "Robinson R66", "Robinson R66 G-CIZG.jpg"),
    ("B06", "Bell 206", "LAPD Bell 206 Jetranger.jpg"),
    ("B407", "Bell 407", "Nassau County Police Bell 407.jpg"),
    ("B412", "Bell 412", "(1)Police Helicopter 039.jpg"),
    ("B429", "Bell 429", "8-19-11 NEW 2010 MERCY FLIGHT 5 AT WCCH (modified).jpg"),
    ("AS50", "Airbus AS350", "RAN squirrel helicopter at melb GP 08.jpg"),
    ("EC30", "Airbus EC130", "Eurocopter 130 SP-MTB 3 (modified).jpg"),
    ("EC35", "Airbus EC135", "EC-135 - RIAT 2011 (6199185182).jpg"),
    ("EC45", "Airbus EC145", "Stanford EC145.jpg"),
    ("A109", "Leonardo AW109", "RAF A109.jpg"),
    ("A139", "Leonardo AW139",
     "Augusta Westland AW-139 EC-KXA de Helimer, Salvamento Marítimo (cropped).jpg"),
    ("H500", "MD 500", "Md helicopters md-500e g-sscl arp.jpg"),
    ("MD52", "MD 520N", "McDonnell Douglas MD-520N AN0320582.jpg"),
    ("S76", "Sikorsky S-76", "Pesca 1 (3737941060).jpg"),
    # Military
    ("H60", "Sikorsky H-60 Black Hawk", "National-Guard-UH-60-Black-Hawk-operations-at-Fort-McCoy.jpg"),
    ("H64", "Boeing AH-64 Apache", "AH-64D Apache Longbow.jpg"),
    ("H47", "Boeing CH-47 Chinook",
     "CH-47 assigned to 3rd General Support Aviation Battalion, 82nd Combat Aviation Brigade.jpg"),
    ("H53S", "Sikorsky CH-53E Super Stallion",
     "A CH-53E Super Stallion with the 22nd Marine Expeditionary Unit.jpg"),
    ("UH1Y", "Bell UH-1Y Venom", "UH-1Y Venom.jpg"),
    ("V22", "Bell Boeing V-22 Osprey", "MV-22 mcas Miramar 2014.JPG"),
    ("F18S", "Boeing F/A-18 Super Hornet",
     "US Navy 071203-N-8923M-074 An F-A-18F Super Hornet, from the Red Rippers of Strike Fighter Squadron"
     " (VFA) 11, makes a sharp turn above the flight deck aboard the Nimitz-class nuclear-powered aircraft"
     " carrier USS Harry S. Truman.jpg"),
    ("F35", "Lockheed Martin F-35", "F-35A flight (cropped).jpg"),
    ("F16", "F-16 Fighting Falcon", "F-16 June 2008.jpg"),
    ("F5", "Northrop F-5", "J-3005.jpg"),
    ("P8", "Boeing P-8 Poseidon", "US Navy P-8 Poseidon taking off at Perth Airport.jpg"),
    ("C17", "Boeing C-17 Globemaster III", "C-17 test sortie.jpg"),
    ("C30J", "Lockheed Martin C-130J Hercules", "C-130J 135th AS Maryland ANG in flight.jpg"),
    ("C130", "Lockheed C-130 Hercules", "Lockheed C-130 Hercules.jpg"),
    ("E2", "E-2 Hawkeye", "E-2D Advanced Hawkeye aircraft conduct a test flight.jpg"),
    ("C2", "Grumman C-2 Greyhound", "C-2A NP-2000 VRC-40 in flight 2009 (modified).jpg"),
    ("T38", "Northrop T-38 Talon", "T-38 Talon over Edwards AFB.jpg"),
    ("TEX2", "Beechcraft T-6 Texan II", "T-6A Texan II.jpg"),
)
_BY_CODE = {
    code: (model, file) for codes, model, file in _MODELS for code in codes.split()
}


class _Class(NamedTuple):
    """Ships built to one design."""

    meters: float
    shown: str
    file: str
    names: str


# United States government ships, whose sisters look alike to anyone on shore.
_CLASSES = (
    _Class(227, "USNS John Lewis", "USNS John Lewis (T-AO-205) underway at sea, in 2022 (220728-N-N2201-001).JPG",
           "John Lewis; Harvey Milk; Oscar V Peterson; Earl Warren; Robert F Kennedy; Lucy Stone; Sojourner Truth;"
           "Thurgood Marshall; Ruth Bader Ginsburg; Harriet Tubman"),
    _Class(206, "USNS Big Horn", "USNS Big Horn T-AO-198.jpg",
           "Henry J Kaiser; Joshua Humphreys; John Lenthall; Walter S Diehl; Leroy Grumman; Kanawha; Pecos; Big Horn;"
           "Tippecanoe; Guadalupe; Patuxent; Yukon; Laramie; Rappahannock; John Ericsson"),
    _Class(210, "USNS Sacagawea",
           "US Navy 080718-N-1082Z-027 The Military Sealift Command dry cargo-ammunition ship USNS Sacagawea"
           " (T-AKE 2) steams in the Atlantic Ocean as an MH-60S Seahawk assigned to Helicopter Sea Combat"
           " Squadron (HSC) 28.jpg",
           "Lewis and Clark; Sacagawea; Alan Shepard; Richard E Byrd; Robert E Peary; Amelia Earhart; Carl Brashear;"
           "Wally Schirra; Matthew Perry; Charles Drew; Washington Chambers; William McLean; Medgar Evers;"
           "Cesar Chavez"),
    _Class(103, "USNS Burlington", "USNS Burlington (T-EPF 10).jpg",
           "Spearhead; Choctaw County; Millinocket; Fall River; Trenton; Brunswick; Carson City; Yuma;"
           "City of Bismarck; Burlington; Puerto Rico; Newport; Apalachicola; Cody; Point Loma"),
    _Class(272, "USNS Mercy",
           "US Navy 050404-N-6665R-174 The Military Sealift Command (MSC) hospital ship USNS Mercy (T-AH 19)"
           " underway off the coast of Nias, Indonesia in the Indian Ocean.jpg", "Mercy; Comfort"),
    _Class(239, "USS Lewis B. Puller", "USNS Lewis B. Puller (T-ESB-3) departs Naval Station Norfolk on 10 July 2017.JPG",
           "Lewis B Puller; Hershel Woody Williams; Miguel Keith; John L Canley; Robert E Simanek;"
           "Hector A Cafferata Jr"),
    _Class(239, "USNS John Glenn", "USNS John Glenn (T-MLP-2) underway in January 2014.jpg",
           "Montford Point; John Glenn"),
    _Class(290, "USNS Watson", "Watson (T-AKR-310).jpg",
           "Watson; Sisler; Dahl; Red Cloud; Charlton; Watkins; Pomeroy; Soderman"),
    _Class(290, "USNS Bob Hope", "USNS Bob Hope (T-AKR 300) at anchorage in Souda harbor.jpg",
           "Bob Hope; Fisher; Seay; Mendonca; Pililaau; Brittin; Benavidez"),
    _Class(127, "USCGC Bertholf", "USCG National Security Cutter BERTHOLF (WMSL-750).jpeg",
           "Bertholf; Waesche; Stratton; Hamilton; James; Munro; Kimball; Midgett; Stone; Calhoun"),
    _Class(208, "USS San Diego", "USS San Diego (LPD-22) underway in February 2014.JPG",
           "San Antonio; New Orleans; Mesa Verde; Green Bay; New York; San Diego; Anchorage; Arlington; Somerset;"
           "John P Murtha; Portland; Fort Lauderdale; Richard M McCool Jr"),
)


def typical_aircraft(code: str) -> tuple[str, str] | None:
    """The file for a type code, and what to say about it."""
    if (found := _BY_CODE.get(code.strip().upper())) is None:
        return None
    return found[1], f"Typical {found[0]}, not this aircraft"


def sister_ship(name: str, flag: str, meters: float | None) -> tuple[str, str] | None:
    """The same for a ship. Its flag and length must fit, as names are shared."""
    key = name_key(name)
    if not key or flag != "US" or meters is None:
        return None
    for group in _CLASSES:
        if abs(meters - group.meters) > group.meters * 0.06:
            continue
        if key in map(name_key, group.names.split(";")):
            own = key == name_key(group.shown)
            return group.file, "" if own else f"Sister ship {group.shown}, not this ship"
    return None
