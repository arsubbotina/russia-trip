-- База данных сайта Russia Trip: Москва, Санкт-Петербург, Казань (SQLite)
-- Таблицы: cities, categories, places, tags, place_tags, place_distances, users, trip_requests, routes, route_items
-- Представления: popular_routes, route_details, nearby_places, route_legs
BEGIN TRANSACTION;
CREATE TABLE categories (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL UNIQUE
);
INSERT INTO "categories" VALUES(1,'Музей');
INSERT INTO "categories" VALUES(2,'Храм / архитектура');
INSERT INTO "categories" VALUES(3,'Парк');
INSERT INTO "categories" VALUES(4,'Улица / площадь');
INSERT INTO "categories" VALUES(5,'Театр');
INSERT INTO "categories" VALUES(6,'Смотровая площадка');
INSERT INTO "categories" VALUES(7,'Шопинг');
CREATE TABLE cities (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL UNIQUE,
    lat       REAL NOT NULL,          -- центр города
    lon       REAL NOT NULL
, tagline TEXT, photo TEXT, sort_order INTEGER, aliases TEXT);
INSERT INTO "cities" VALUES(1,'Москва',55.7558,37.6173,'Красная площадь','assets/moscow-1400.jpg',1,'мск');
INSERT INTO "cities" VALUES(2,'Санкт-Петербург',59.9343,30.3351,'Исаакиевский собор','assets/spb-1400.jpg',3,'спб,питер,петербург,санкт петербург,ленинград');
INSERT INTO "cities" VALUES(3,'Казань',55.7887,49.1221,'Мечеть Кул-Шариф','assets/kazan-1400.jpg',2,'');
CREATE TABLE place_distances (
    place_a     INTEGER NOT NULL REFERENCES places(id),
    place_b     INTEGER NOT NULL REFERENCES places(id),
    distance_km REAL    NOT NULL,   -- по прямой
    walk_min    INTEGER NOT NULL,   -- оценка пешком: прямая x1.3, 5 км/ч
    PRIMARY KEY (place_a, place_b)
);
INSERT INTO "place_distances" VALUES(1,2,0.3,5);
INSERT INTO "place_distances" VALUES(1,3,0.21,3);
INSERT INTO "place_distances" VALUES(1,4,0.1,2);
INSERT INTO "place_distances" VALUES(1,5,0.7,11);
INSERT INTO "place_distances" VALUES(1,6,0.54,8);
INSERT INTO "place_distances" VALUES(1,7,1.4,22);
INSERT INTO "place_distances" VALUES(1,8,1.39,22);
INSERT INTO "place_distances" VALUES(1,9,3.06,48);
INSERT INTO "place_distances" VALUES(1,10,1.96,31);
INSERT INTO "place_distances" VALUES(1,11,8.1,126);
INSERT INTO "place_distances" VALUES(1,12,6.44,101);
INSERT INTO "place_distances" VALUES(1,13,5.17,81);
INSERT INTO "place_distances" VALUES(2,1,0.3,5);
INSERT INTO "place_distances" VALUES(2,3,0.35,6);
INSERT INTO "place_distances" VALUES(2,4,0.39,6);
INSERT INTO "place_distances" VALUES(2,5,0.9,14);
INSERT INTO "place_distances" VALUES(2,6,0.66,10);
INSERT INTO "place_distances" VALUES(2,7,1.11,17);
INSERT INTO "place_distances" VALUES(2,8,1.2,19);
INSERT INTO "place_distances" VALUES(2,9,2.78,43);
INSERT INTO "place_distances" VALUES(2,10,1.71,27);
INSERT INTO "place_distances" VALUES(2,11,8.33,130);
INSERT INTO "place_distances" VALUES(2,12,6.15,96);
INSERT INTO "place_distances" VALUES(2,13,4.95,77);
INSERT INTO "place_distances" VALUES(3,1,0.21,3);
INSERT INTO "place_distances" VALUES(3,2,0.35,6);
INSERT INTO "place_distances" VALUES(3,4,0.26,4);
INSERT INTO "place_distances" VALUES(3,5,0.89,14);
INSERT INTO "place_distances" VALUES(3,6,0.34,5);
INSERT INTO "place_distances" VALUES(3,7,1.4,22);
INSERT INTO "place_distances" VALUES(3,8,1.24,19);
INSERT INTO "place_distances" VALUES(3,9,2.98,46);
INSERT INTO "place_distances" VALUES(3,10,2.07,32);
INSERT INTO "place_distances" VALUES(3,11,8.23,128);
INSERT INTO "place_distances" VALUES(3,12,6.42,100);
INSERT INTO "place_distances" VALUES(3,13,5.3,83);
INSERT INTO "place_distances" VALUES(4,1,0.1,2);
INSERT INTO "place_distances" VALUES(4,2,0.39,6);
INSERT INTO "place_distances" VALUES(4,3,0.26,4);
INSERT INTO "place_distances" VALUES(4,5,0.63,10);
INSERT INTO "place_distances" VALUES(4,6,0.56,9);
INSERT INTO "place_distances" VALUES(4,7,1.5,23);
INSERT INTO "place_distances" VALUES(4,8,1.48,23);
INSERT INTO "place_distances" VALUES(4,9,3.16,49);
INSERT INTO "place_distances" VALUES(4,10,2.02,32);
INSERT INTO "place_distances" VALUES(4,11,8.0,125);
INSERT INTO "place_distances" VALUES(4,12,6.54,102);
INSERT INTO "place_distances" VALUES(4,13,5.23,82);
INSERT INTO "place_distances" VALUES(5,1,0.7,11);
INSERT INTO "place_distances" VALUES(5,2,0.9,14);
INSERT INTO "place_distances" VALUES(5,3,0.89,14);
INSERT INTO "place_distances" VALUES(5,4,0.63,10);
INSERT INTO "place_distances" VALUES(5,6,1.15,18);
INSERT INTO "place_distances" VALUES(5,7,1.9,30);
INSERT INTO "place_distances" VALUES(5,8,2.08,33);
INSERT INTO "place_distances" VALUES(5,9,3.66,57);
INSERT INTO "place_distances" VALUES(5,10,2.12,33);
INSERT INTO "place_distances" VALUES(5,11,7.43,116);
INSERT INTO "place_distances" VALUES(5,12,6.9,108);
INSERT INTO "place_distances" VALUES(5,13,5.15,80);
INSERT INTO "place_distances" VALUES(6,1,0.54,8);
INSERT INTO "place_distances" VALUES(6,2,0.66,10);
INSERT INTO "place_distances" VALUES(6,3,0.34,5);
INSERT INTO "place_distances" VALUES(6,4,0.56,9);
INSERT INTO "place_distances" VALUES(6,5,1.15,18);
INSERT INTO "place_distances" VALUES(6,7,1.58,25);
INSERT INTO "place_distances" VALUES(6,8,1.18,18);
INSERT INTO "place_distances" VALUES(6,9,3.01,47);
INSERT INTO "place_distances" VALUES(6,10,2.35,37);
INSERT INTO "place_distances" VALUES(6,11,8.35,130);
INSERT INTO "place_distances" VALUES(6,12,6.54,102);
INSERT INTO "place_distances" VALUES(6,13,5.6,87);
INSERT INTO "place_distances" VALUES(7,1,1.4,22);
INSERT INTO "place_distances" VALUES(7,2,1.11,17);
INSERT INTO "place_distances" VALUES(7,3,1.4,22);
INSERT INTO "place_distances" VALUES(7,4,1.5,23);
INSERT INTO "place_distances" VALUES(7,5,1.9,30);
INSERT INTO "place_distances" VALUES(7,6,1.58,25);
INSERT INTO "place_distances" VALUES(7,8,1.03,16);
INSERT INTO "place_distances" VALUES(7,9,1.8,28);
INSERT INTO "place_distances" VALUES(7,10,1.08,17);
INSERT INTO "place_distances" VALUES(7,11,9.27,145);
INSERT INTO "place_distances" VALUES(7,12,5.04,79);
INSERT INTO "place_distances" VALUES(7,13,4.23,66);
INSERT INTO "place_distances" VALUES(8,1,1.39,22);
INSERT INTO "place_distances" VALUES(8,2,1.2,19);
INSERT INTO "place_distances" VALUES(8,3,1.24,19);
INSERT INTO "place_distances" VALUES(8,4,1.48,23);
INSERT INTO "place_distances" VALUES(8,5,2.08,33);
INSERT INTO "place_distances" VALUES(8,6,1.18,18);
INSERT INTO "place_distances" VALUES(8,7,1.03,16);
INSERT INTO "place_distances" VALUES(8,9,1.87,29);
INSERT INTO "place_distances" VALUES(8,10,2.1,33);
INSERT INTO "place_distances" VALUES(8,11,9.48,148);
INSERT INTO "place_distances" VALUES(8,12,5.47,85);
INSERT INTO "place_distances" VALUES(8,13,5.23,82);
INSERT INTO "place_distances" VALUES(9,1,3.06,48);
INSERT INTO "place_distances" VALUES(9,2,2.78,43);
INSERT INTO "place_distances" VALUES(9,3,2.98,46);
INSERT INTO "place_distances" VALUES(9,4,3.16,49);
INSERT INTO "place_distances" VALUES(9,5,3.66,57);
INSERT INTO "place_distances" VALUES(9,6,3.01,47);
INSERT INTO "place_distances" VALUES(9,7,1.8,28);
INSERT INTO "place_distances" VALUES(9,8,1.87,29);
INSERT INTO "place_distances" VALUES(9,10,2.41,38);
INSERT INTO "place_distances" VALUES(9,11,11.07,173);
INSERT INTO "place_distances" VALUES(9,12,3.65,57);
INSERT INTO "place_distances" VALUES(9,13,4.56,71);
INSERT INTO "place_distances" VALUES(10,1,1.96,31);
INSERT INTO "place_distances" VALUES(10,2,1.71,27);
INSERT INTO "place_distances" VALUES(10,3,2.07,32);
INSERT INTO "place_distances" VALUES(10,4,2.02,32);
INSERT INTO "place_distances" VALUES(10,5,2.12,33);
INSERT INTO "place_distances" VALUES(10,6,2.35,37);
INSERT INTO "place_distances" VALUES(10,7,1.08,17);
INSERT INTO "place_distances" VALUES(10,8,2.1,33);
INSERT INTO "place_distances" VALUES(10,9,2.41,38);
INSERT INTO "place_distances" VALUES(10,11,9.01,141);
INSERT INTO "place_distances" VALUES(10,12,4.95,77);
INSERT INTO "place_distances" VALUES(10,13,3.25,51);
INSERT INTO "place_distances" VALUES(11,1,8.1,126);
INSERT INTO "place_distances" VALUES(11,2,8.33,130);
INSERT INTO "place_distances" VALUES(11,3,8.23,128);
INSERT INTO "place_distances" VALUES(11,4,8.0,125);
INSERT INTO "place_distances" VALUES(11,5,7.43,116);
INSERT INTO "place_distances" VALUES(11,6,8.35,130);
INSERT INTO "place_distances" VALUES(11,7,9.27,145);
INSERT INTO "place_distances" VALUES(11,8,9.48,148);
INSERT INTO "place_distances" VALUES(11,9,11.07,173);
INSERT INTO "place_distances" VALUES(11,10,9.01,141);
INSERT INTO "place_distances" VALUES(11,12,13.93,217);
INSERT INTO "place_distances" VALUES(11,13,10.53,164);
INSERT INTO "place_distances" VALUES(12,1,6.44,101);
INSERT INTO "place_distances" VALUES(12,2,6.15,96);
INSERT INTO "place_distances" VALUES(12,3,6.42,100);
INSERT INTO "place_distances" VALUES(12,4,6.54,102);
INSERT INTO "place_distances" VALUES(12,5,6.9,108);
INSERT INTO "place_distances" VALUES(12,6,6.54,102);
INSERT INTO "place_distances" VALUES(12,7,5.04,79);
INSERT INTO "place_distances" VALUES(12,8,5.47,85);
INSERT INTO "place_distances" VALUES(12,9,3.65,57);
INSERT INTO "place_distances" VALUES(12,10,4.95,77);
INSERT INTO "place_distances" VALUES(12,11,13.93,217);
INSERT INTO "place_distances" VALUES(12,13,4.47,70);
INSERT INTO "place_distances" VALUES(13,1,5.17,81);
INSERT INTO "place_distances" VALUES(13,2,4.95,77);
INSERT INTO "place_distances" VALUES(13,3,5.3,83);
INSERT INTO "place_distances" VALUES(13,4,5.23,82);
INSERT INTO "place_distances" VALUES(13,5,5.15,80);
INSERT INTO "place_distances" VALUES(13,6,5.6,87);
INSERT INTO "place_distances" VALUES(13,7,4.23,66);
INSERT INTO "place_distances" VALUES(13,8,5.23,82);
INSERT INTO "place_distances" VALUES(13,9,4.56,71);
INSERT INTO "place_distances" VALUES(13,10,3.25,51);
INSERT INTO "place_distances" VALUES(13,11,10.53,164);
INSERT INTO "place_distances" VALUES(13,12,4.47,70);
INSERT INTO "place_distances" VALUES(14,15,0.1,2);
INSERT INTO "place_distances" VALUES(14,16,0.79,12);
INSERT INTO "place_distances" VALUES(14,17,0.79,12);
INSERT INTO "place_distances" VALUES(14,18,0.79,12);
INSERT INTO "place_distances" VALUES(14,19,1.3,20);
INSERT INTO "place_distances" VALUES(14,20,1.14,18);
INSERT INTO "place_distances" VALUES(14,21,0.84,13);
INSERT INTO "place_distances" VALUES(14,22,1.3,20);
INSERT INTO "place_distances" VALUES(14,23,1.89,29);
INSERT INTO "place_distances" VALUES(14,24,2.15,34);
INSERT INTO "place_distances" VALUES(14,25,0.99,15);
INSERT INTO "place_distances" VALUES(14,26,23.41,365);
INSERT INTO "place_distances" VALUES(14,27,0.76,12);
INSERT INTO "place_distances" VALUES(15,14,0.1,2);
INSERT INTO "place_distances" VALUES(15,16,0.78,12);
INSERT INTO "place_distances" VALUES(15,17,0.81,13);
INSERT INTO "place_distances" VALUES(15,18,0.73,11);
INSERT INTO "place_distances" VALUES(15,19,1.2,19);
INSERT INTO "place_distances" VALUES(15,20,1.21,19);
INSERT INTO "place_distances" VALUES(15,21,0.74,12);
INSERT INTO "place_distances" VALUES(15,22,1.28,20);
INSERT INTO "place_distances" VALUES(15,23,1.86,29);
INSERT INTO "place_distances" VALUES(15,24,2.18,34);
INSERT INTO "place_distances" VALUES(15,25,0.91,14);
INSERT INTO "place_distances" VALUES(15,26,23.45,366);
INSERT INTO "place_distances" VALUES(15,27,0.66,10);
INSERT INTO "place_distances" VALUES(16,14,0.79,12);
INSERT INTO "place_distances" VALUES(16,15,0.78,12);
INSERT INTO "place_distances" VALUES(16,17,0.34,5);
INSERT INTO "place_distances" VALUES(16,18,1.43,22);
INSERT INTO "place_distances" VALUES(16,19,1.62,25);
INSERT INTO "place_distances" VALUES(16,20,1.86,29);
INSERT INTO "place_distances" VALUES(16,21,1.04,16);
INSERT INTO "place_distances" VALUES(16,22,2.03,32);
INSERT INTO "place_distances" VALUES(16,23,1.1,17);
INSERT INTO "place_distances" VALUES(16,24,2.94,46);
INSERT INTO "place_distances" VALUES(16,25,1.54,24);
INSERT INTO "place_distances" VALUES(16,26,22.8,356);
INSERT INTO "place_distances" VALUES(16,27,1.11,17);
INSERT INTO "place_distances" VALUES(17,14,0.79,12);
INSERT INTO "place_distances" VALUES(17,15,0.81,13);
INSERT INTO "place_distances" VALUES(17,16,0.34,5);
INSERT INTO "place_distances" VALUES(17,18,1.54,24);
INSERT INTO "place_distances" VALUES(17,19,1.85,29);
INSERT INTO "place_distances" VALUES(17,20,1.71,27);
INSERT INTO "place_distances" VALUES(17,21,1.28,20);
INSERT INTO "place_distances" VALUES(17,22,2.09,33);
INSERT INTO "place_distances" VALUES(17,23,1.24,19);
INSERT INTO "place_distances" VALUES(17,24,2.89,45);
INSERT INTO "place_distances" VALUES(17,25,1.69,26);
INSERT INTO "place_distances" VALUES(17,26,22.65,353);
INSERT INTO "place_distances" VALUES(17,27,1.31,20);
INSERT INTO "place_distances" VALUES(18,14,0.79,12);
INSERT INTO "place_distances" VALUES(18,15,0.73,11);
INSERT INTO "place_distances" VALUES(18,16,1.43,22);
INSERT INTO "place_distances" VALUES(18,17,1.54,24);
INSERT INTO "place_distances" VALUES(18,19,0.73,11);
INSERT INTO "place_distances" VALUES(18,20,1.29,20);
INSERT INTO "place_distances" VALUES(18,21,0.69,11);
INSERT INTO "place_distances" VALUES(18,22,0.64,10);
INSERT INTO "place_distances" VALUES(18,23,2.44,38);
INSERT INTO "place_distances" VALUES(18,24,1.76,27);
INSERT INTO "place_distances" VALUES(18,25,0.25,4);
INSERT INTO "place_distances" VALUES(18,26,24.18,377);
INSERT INTO "place_distances" VALUES(18,27,0.51,8);
INSERT INTO "place_distances" VALUES(19,14,1.3,20);
INSERT INTO "place_distances" VALUES(19,15,1.2,19);
INSERT INTO "place_distances" VALUES(19,16,1.62,25);
INSERT INTO "place_distances" VALUES(19,17,1.85,29);
INSERT INTO "place_distances" VALUES(19,18,0.73,11);
INSERT INTO "place_distances" VALUES(19,20,2.03,32);
INSERT INTO "place_distances" VALUES(19,21,0.57,9);
INSERT INTO "place_distances" VALUES(19,22,1.15,18);
INSERT INTO "place_distances" VALUES(19,23,2.39,37);
INSERT INTO "place_distances" VALUES(19,24,2.34,36);
INSERT INTO "place_distances" VALUES(19,25,0.52,8);
INSERT INTO "place_distances" VALUES(19,26,24.38,380);
INSERT INTO "place_distances" VALUES(19,27,0.55,9);
INSERT INTO "place_distances" VALUES(20,14,1.14,18);
INSERT INTO "place_distances" VALUES(20,15,1.21,19);
INSERT INTO "place_distances" VALUES(20,16,1.86,29);
INSERT INTO "place_distances" VALUES(20,17,1.71,27);
INSERT INTO "place_distances" VALUES(20,18,1.29,20);
INSERT INTO "place_distances" VALUES(20,19,2.03,32);
INSERT INTO "place_distances" VALUES(20,21,1.82,28);
INSERT INTO "place_distances" VALUES(20,22,1.23,19);
INSERT INTO "place_distances" VALUES(20,23,2.94,46);
INSERT INTO "place_distances" VALUES(20,24,1.31,21);
INSERT INTO "place_distances" VALUES(20,25,1.53,24);
INSERT INTO "place_distances" VALUES(20,26,23.83,372);
INSERT INTO "place_distances" VALUES(20,27,1.66,26);
INSERT INTO "place_distances" VALUES(21,14,0.84,13);
INSERT INTO "place_distances" VALUES(21,15,0.74,12);
INSERT INTO "place_distances" VALUES(21,16,1.04,16);
INSERT INTO "place_distances" VALUES(21,17,1.28,20);
INSERT INTO "place_distances" VALUES(21,18,0.69,11);
INSERT INTO "place_distances" VALUES(21,19,0.57,9);
INSERT INTO "place_distances" VALUES(21,20,1.82,28);
INSERT INTO "place_distances" VALUES(21,22,1.31,20);
INSERT INTO "place_distances" VALUES(21,23,1.87,29);
INSERT INTO "place_distances" VALUES(21,24,2.45,38);
INSERT INTO "place_distances" VALUES(21,25,0.65,10);
INSERT INTO "place_distances" VALUES(21,26,23.81,371);
INSERT INTO "place_distances" VALUES(21,27,0.18,3);
INSERT INTO "place_distances" VALUES(22,14,1.3,20);
INSERT INTO "place_distances" VALUES(22,15,1.28,20);
INSERT INTO "place_distances" VALUES(22,16,2.03,32);
INSERT INTO "place_distances" VALUES(22,17,2.09,33);
INSERT INTO "place_distances" VALUES(22,18,0.64,10);
INSERT INTO "place_distances" VALUES(22,19,1.15,18);
INSERT INTO "place_distances" VALUES(22,20,1.23,19);
INSERT INTO "place_distances" VALUES(22,21,1.31,20);
INSERT INTO "place_distances" VALUES(22,23,3.07,48);
INSERT INTO "place_distances" VALUES(22,24,1.19,19);
INSERT INTO "place_distances" VALUES(22,25,0.69,11);
INSERT INTO "place_distances" VALUES(22,26,24.69,385);
INSERT INTO "place_distances" VALUES(22,27,1.13,18);
INSERT INTO "place_distances" VALUES(23,14,1.89,29);
INSERT INTO "place_distances" VALUES(23,15,1.86,29);
INSERT INTO "place_distances" VALUES(23,16,1.1,17);
INSERT INTO "place_distances" VALUES(23,17,1.24,19);
INSERT INTO "place_distances" VALUES(23,18,2.44,38);
INSERT INTO "place_distances" VALUES(23,19,2.39,37);
INSERT INTO "place_distances" VALUES(23,20,2.94,46);
INSERT INTO "place_distances" VALUES(23,21,1.87,29);
INSERT INTO "place_distances" VALUES(23,22,3.07,48);
INSERT INTO "place_distances" VALUES(23,24,4.03,63);
INSERT INTO "place_distances" VALUES(23,25,2.49,39);
INSERT INTO "place_distances" VALUES(23,26,22.04,344);
INSERT INTO "place_distances" VALUES(23,27,2.01,31);
INSERT INTO "place_distances" VALUES(24,14,2.15,34);
INSERT INTO "place_distances" VALUES(24,15,2.18,34);
INSERT INTO "place_distances" VALUES(24,16,2.94,46);
INSERT INTO "place_distances" VALUES(24,17,2.89,45);
INSERT INTO "place_distances" VALUES(24,18,1.76,27);
INSERT INTO "place_distances" VALUES(24,19,2.34,36);
INSERT INTO "place_distances" VALUES(24,20,1.31,21);
INSERT INTO "place_distances" VALUES(24,21,2.45,38);
INSERT INTO "place_distances" VALUES(24,22,1.19,19);
INSERT INTO "place_distances" VALUES(24,23,4.03,63);
INSERT INTO "place_distances" VALUES(24,25,1.87,29);
INSERT INTO "place_distances" VALUES(24,26,25.12,392);
INSERT INTO "place_distances" VALUES(24,27,2.27,35);
INSERT INTO "place_distances" VALUES(25,14,0.99,15);
INSERT INTO "place_distances" VALUES(25,15,0.91,14);
INSERT INTO "place_distances" VALUES(25,16,1.54,24);
INSERT INTO "place_distances" VALUES(25,17,1.69,26);
INSERT INTO "place_distances" VALUES(25,18,0.25,4);
INSERT INTO "place_distances" VALUES(25,19,0.52,8);
INSERT INTO "place_distances" VALUES(25,20,1.53,24);
INSERT INTO "place_distances" VALUES(25,21,0.65,10);
INSERT INTO "place_distances" VALUES(25,22,0.69,11);
INSERT INTO "place_distances" VALUES(25,23,2.49,39);
INSERT INTO "place_distances" VALUES(25,24,1.87,29);
INSERT INTO "place_distances" VALUES(25,26,24.33,380);
INSERT INTO "place_distances" VALUES(25,27,0.48,8);
INSERT INTO "place_distances" VALUES(26,14,23.41,365);
INSERT INTO "place_distances" VALUES(26,15,23.45,366);
INSERT INTO "place_distances" VALUES(26,16,22.8,356);
INSERT INTO "place_distances" VALUES(26,17,22.65,353);
INSERT INTO "place_distances" VALUES(26,18,24.18,377);
INSERT INTO "place_distances" VALUES(26,19,24.38,380);
INSERT INTO "place_distances" VALUES(26,20,23.83,372);
INSERT INTO "place_distances" VALUES(26,21,23.81,371);
INSERT INTO "place_distances" VALUES(26,22,24.69,385);
INSERT INTO "place_distances" VALUES(26,23,22.04,344);
INSERT INTO "place_distances" VALUES(26,24,25.12,392);
INSERT INTO "place_distances" VALUES(26,25,24.33,380);
INSERT INTO "place_distances" VALUES(26,27,23.9,373);
INSERT INTO "place_distances" VALUES(27,14,0.76,12);
INSERT INTO "place_distances" VALUES(27,15,0.66,10);
INSERT INTO "place_distances" VALUES(27,16,1.11,17);
INSERT INTO "place_distances" VALUES(27,17,1.31,20);
INSERT INTO "place_distances" VALUES(27,18,0.51,8);
INSERT INTO "place_distances" VALUES(27,19,0.55,9);
INSERT INTO "place_distances" VALUES(27,20,1.66,26);
INSERT INTO "place_distances" VALUES(27,21,0.18,3);
INSERT INTO "place_distances" VALUES(27,22,1.13,18);
INSERT INTO "place_distances" VALUES(27,23,2.01,31);
INSERT INTO "place_distances" VALUES(27,24,2.27,35);
INSERT INTO "place_distances" VALUES(27,25,0.48,8);
INSERT INTO "place_distances" VALUES(27,26,23.9,373);
INSERT INTO "place_distances" VALUES(28,29,0.08,1);
INSERT INTO "place_distances" VALUES(28,30,0.09,1);
INSERT INTO "place_distances" VALUES(28,31,1.51,24);
INSERT INTO "place_distances" VALUES(28,32,1.35,21);
INSERT INTO "place_distances" VALUES(28,33,1.79,28);
INSERT INTO "place_distances" VALUES(28,34,1.44,22);
INSERT INTO "place_distances" VALUES(28,35,0.4,6);
INSERT INTO "place_distances" VALUES(28,36,0.74,11);
INSERT INTO "place_distances" VALUES(28,37,1.54,24);
INSERT INTO "place_distances" VALUES(28,38,0.1,2);
INSERT INTO "place_distances" VALUES(29,28,0.08,1);
INSERT INTO "place_distances" VALUES(29,30,0.1,2);
INSERT INTO "place_distances" VALUES(29,31,1.58,25);
INSERT INTO "place_distances" VALUES(29,32,1.41,22);
INSERT INTO "place_distances" VALUES(29,33,1.86,29);
INSERT INTO "place_distances" VALUES(29,34,1.52,24);
INSERT INTO "place_distances" VALUES(29,35,0.48,7);
INSERT INTO "place_distances" VALUES(29,36,0.68,11);
INSERT INTO "place_distances" VALUES(29,37,1.5,23);
INSERT INTO "place_distances" VALUES(29,38,0.05,1);
INSERT INTO "place_distances" VALUES(30,28,0.09,1);
INSERT INTO "place_distances" VALUES(30,29,0.1,2);
INSERT INTO "place_distances" VALUES(30,31,1.56,24);
INSERT INTO "place_distances" VALUES(30,32,1.43,22);
INSERT INTO "place_distances" VALUES(30,33,1.87,29);
INSERT INTO "place_distances" VALUES(30,34,1.49,23);
INSERT INTO "place_distances" VALUES(30,35,0.46,7);
INSERT INTO "place_distances" VALUES(30,36,0.65,10);
INSERT INTO "place_distances" VALUES(30,37,1.45,23);
INSERT INTO "place_distances" VALUES(30,38,0.06,1);
INSERT INTO "place_distances" VALUES(31,28,1.51,24);
INSERT INTO "place_distances" VALUES(31,29,1.58,25);
INSERT INTO "place_distances" VALUES(31,30,1.56,24);
INSERT INTO "place_distances" VALUES(31,32,0.56,9);
INSERT INTO "place_distances" VALUES(31,33,0.6,9);
INSERT INTO "place_distances" VALUES(31,34,0.07,1);
INSERT INTO "place_distances" VALUES(31,35,1.11,17);
INSERT INTO "place_distances" VALUES(31,36,2.18,34);
INSERT INTO "place_distances" VALUES(31,37,2.82,44);
INSERT INTO "place_distances" VALUES(31,38,1.6,25);
INSERT INTO "place_distances" VALUES(32,28,1.35,21);
INSERT INTO "place_distances" VALUES(32,29,1.41,22);
INSERT INTO "place_distances" VALUES(32,30,1.43,22);
INSERT INTO "place_distances" VALUES(32,31,0.56,9);
INSERT INTO "place_distances" VALUES(32,33,0.45,7);
INSERT INTO "place_distances" VALUES(32,34,0.55,9);
INSERT INTO "place_distances" VALUES(32,35,0.98,15);
INSERT INTO "place_distances" VALUES(32,36,2.08,32);
INSERT INTO "place_distances" VALUES(32,37,2.83,44);
INSERT INTO "place_distances" VALUES(32,38,1.44,23);
INSERT INTO "place_distances" VALUES(33,28,1.79,28);
INSERT INTO "place_distances" VALUES(33,29,1.86,29);
INSERT INTO "place_distances" VALUES(33,30,1.87,29);
INSERT INTO "place_distances" VALUES(33,31,0.6,9);
INSERT INTO "place_distances" VALUES(33,32,0.45,7);
INSERT INTO "place_distances" VALUES(33,34,0.65,10);
INSERT INTO "place_distances" VALUES(33,35,1.41,22);
INSERT INTO "place_distances" VALUES(33,36,2.52,39);
INSERT INTO "place_distances" VALUES(33,37,3.25,51);
INSERT INTO "place_distances" VALUES(33,38,1.89,29);
INSERT INTO "place_distances" VALUES(34,28,1.44,22);
INSERT INTO "place_distances" VALUES(34,29,1.52,24);
INSERT INTO "place_distances" VALUES(34,30,1.49,23);
INSERT INTO "place_distances" VALUES(34,31,0.07,1);
INSERT INTO "place_distances" VALUES(34,32,0.55,9);
INSERT INTO "place_distances" VALUES(34,33,0.65,10);
INSERT INTO "place_distances" VALUES(34,35,1.04,16);
INSERT INTO "place_distances" VALUES(34,36,2.11,33);
INSERT INTO "place_distances" VALUES(34,37,2.75,43);
INSERT INTO "place_distances" VALUES(34,38,1.53,24);
INSERT INTO "place_distances" VALUES(35,28,0.4,6);
INSERT INTO "place_distances" VALUES(35,29,0.48,7);
INSERT INTO "place_distances" VALUES(35,30,0.46,7);
INSERT INTO "place_distances" VALUES(35,31,1.11,17);
INSERT INTO "place_distances" VALUES(35,32,0.98,15);
INSERT INTO "place_distances" VALUES(35,33,1.41,22);
INSERT INTO "place_distances" VALUES(35,34,1.04,16);
INSERT INTO "place_distances" VALUES(35,36,1.11,17);
INSERT INTO "place_distances" VALUES(35,37,1.85,29);
INSERT INTO "place_distances" VALUES(35,38,0.5,8);
INSERT INTO "place_distances" VALUES(36,28,0.74,11);
INSERT INTO "place_distances" VALUES(36,29,0.68,11);
INSERT INTO "place_distances" VALUES(36,30,0.65,10);
INSERT INTO "place_distances" VALUES(36,31,2.18,34);
INSERT INTO "place_distances" VALUES(36,32,2.08,32);
INSERT INTO "place_distances" VALUES(36,33,2.52,39);
INSERT INTO "place_distances" VALUES(36,34,2.11,33);
INSERT INTO "place_distances" VALUES(36,35,1.11,17);
INSERT INTO "place_distances" VALUES(36,37,0.85,13);
INSERT INTO "place_distances" VALUES(36,38,0.64,10);
INSERT INTO "place_distances" VALUES(37,28,1.54,24);
INSERT INTO "place_distances" VALUES(37,29,1.5,23);
INSERT INTO "place_distances" VALUES(37,30,1.45,23);
INSERT INTO "place_distances" VALUES(37,31,2.82,44);
INSERT INTO "place_distances" VALUES(37,32,2.83,44);
INSERT INTO "place_distances" VALUES(37,33,3.25,51);
INSERT INTO "place_distances" VALUES(37,34,2.75,43);
INSERT INTO "place_distances" VALUES(37,35,1.85,29);
INSERT INTO "place_distances" VALUES(37,36,0.85,13);
INSERT INTO "place_distances" VALUES(37,38,1.45,23);
INSERT INTO "place_distances" VALUES(38,28,0.1,2);
INSERT INTO "place_distances" VALUES(38,29,0.05,1);
INSERT INTO "place_distances" VALUES(38,30,0.06,1);
INSERT INTO "place_distances" VALUES(38,31,1.6,25);
INSERT INTO "place_distances" VALUES(38,32,1.44,23);
INSERT INTO "place_distances" VALUES(38,33,1.89,29);
INSERT INTO "place_distances" VALUES(38,34,1.53,24);
INSERT INTO "place_distances" VALUES(38,35,0.5,8);
INSERT INTO "place_distances" VALUES(38,36,0.64,10);
INSERT INTO "place_distances" VALUES(38,37,1.45,23);
CREATE TABLE place_tags (
    place_id INTEGER NOT NULL REFERENCES places(id) ON DELETE CASCADE,
    tag_id   INTEGER NOT NULL REFERENCES tags(id),
    PRIMARY KEY (place_id, tag_id)
);
INSERT INTO "place_tags" VALUES(1,1);
INSERT INTO "place_tags" VALUES(1,2);
INSERT INTO "place_tags" VALUES(1,12);
INSERT INTO "place_tags" VALUES(2,1);
INSERT INTO "place_tags" VALUES(2,3);
INSERT INTO "place_tags" VALUES(2,2);
INSERT INTO "place_tags" VALUES(2,4);
INSERT INTO "place_tags" VALUES(3,4);
INSERT INTO "place_tags" VALUES(3,2);
INSERT INTO "place_tags" VALUES(3,3);
INSERT INTO "place_tags" VALUES(3,1);
INSERT INTO "place_tags" VALUES(4,9);
INSERT INTO "place_tags" VALUES(4,2);
INSERT INTO "place_tags" VALUES(5,8);
INSERT INTO "place_tags" VALUES(5,2);
INSERT INTO "place_tags" VALUES(6,5);
INSERT INTO "place_tags" VALUES(6,6);
INSERT INTO "place_tags" VALUES(6,7);
INSERT INTO "place_tags" VALUES(6,10);
INSERT INTO "place_tags" VALUES(6,11);
INSERT INTO "place_tags" VALUES(6,12);
INSERT INTO "place_tags" VALUES(7,4);
INSERT INTO "place_tags" VALUES(7,2);
INSERT INTO "place_tags" VALUES(8,3);
INSERT INTO "place_tags" VALUES(9,5);
INSERT INTO "place_tags" VALUES(9,6);
INSERT INTO "place_tags" VALUES(9,11);
INSERT INTO "place_tags" VALUES(9,12);
INSERT INTO "place_tags" VALUES(10,12);
INSERT INTO "place_tags" VALUES(10,9);
INSERT INTO "place_tags" VALUES(10,1);
INSERT INTO "place_tags" VALUES(11,5);
INSERT INTO "place_tags" VALUES(11,11);
INSERT INTO "place_tags" VALUES(11,2);
INSERT INTO "place_tags" VALUES(11,12);
INSERT INTO "place_tags" VALUES(12,7);
INSERT INTO "place_tags" VALUES(12,5);
INSERT INTO "place_tags" VALUES(13,10);
INSERT INTO "place_tags" VALUES(13,7);
INSERT INTO "place_tags" VALUES(14,3);
INSERT INTO "place_tags" VALUES(14,2);
INSERT INTO "place_tags" VALUES(14,1);
INSERT INTO "place_tags" VALUES(15,1);
INSERT INTO "place_tags" VALUES(15,2);
INSERT INTO "place_tags" VALUES(15,12);
INSERT INTO "place_tags" VALUES(16,4);
INSERT INTO "place_tags" VALUES(16,2);
INSERT INTO "place_tags" VALUES(16,7);
INSERT INTO "place_tags" VALUES(17,1);
INSERT INTO "place_tags" VALUES(17,12);
INSERT INTO "place_tags" VALUES(17,6);
INSERT INTO "place_tags" VALUES(18,4);
INSERT INTO "place_tags" VALUES(18,2);
INSERT INTO "place_tags" VALUES(19,12);
INSERT INTO "place_tags" VALUES(19,9);
INSERT INTO "place_tags" VALUES(19,2);
INSERT INTO "place_tags" VALUES(20,1);
INSERT INTO "place_tags" VALUES(20,3);
INSERT INTO "place_tags" VALUES(20,6);
INSERT INTO "place_tags" VALUES(21,4);
INSERT INTO "place_tags" VALUES(21,2);
INSERT INTO "place_tags" VALUES(22,5);
INSERT INTO "place_tags" VALUES(22,1);
INSERT INTO "place_tags" VALUES(22,12);
INSERT INTO "place_tags" VALUES(23,8);
INSERT INTO "place_tags" VALUES(24,3);
INSERT INTO "place_tags" VALUES(24,1);
INSERT INTO "place_tags" VALUES(24,6);
INSERT INTO "place_tags" VALUES(24,11);
INSERT INTO "place_tags" VALUES(25,3);
INSERT INTO "place_tags" VALUES(26,5);
INSERT INTO "place_tags" VALUES(26,1);
INSERT INTO "place_tags" VALUES(26,2);
INSERT INTO "place_tags" VALUES(26,6);
INSERT INTO "place_tags" VALUES(26,11);
INSERT INTO "place_tags" VALUES(27,9);
INSERT INTO "place_tags" VALUES(27,2);
INSERT INTO "place_tags" VALUES(28,1);
INSERT INTO "place_tags" VALUES(28,2);
INSERT INTO "place_tags" VALUES(28,3);
INSERT INTO "place_tags" VALUES(28,4);
INSERT INTO "place_tags" VALUES(29,4);
INSERT INTO "place_tags" VALUES(29,2);
INSERT INTO "place_tags" VALUES(30,1);
INSERT INTO "place_tags" VALUES(30,2);
INSERT INTO "place_tags" VALUES(30,7);
INSERT INTO "place_tags" VALUES(31,12);
INSERT INTO "place_tags" VALUES(31,9);
INSERT INTO "place_tags" VALUES(31,1);
INSERT INTO "place_tags" VALUES(32,6);
INSERT INTO "place_tags" VALUES(32,5);
INSERT INTO "place_tags" VALUES(32,12);
INSERT INTO "place_tags" VALUES(33,1);
INSERT INTO "place_tags" VALUES(33,4);
INSERT INTO "place_tags" VALUES(33,12);
INSERT INTO "place_tags" VALUES(34,4);
INSERT INTO "place_tags" VALUES(34,2);
INSERT INTO "place_tags" VALUES(35,2);
INSERT INTO "place_tags" VALUES(36,5);
INSERT INTO "place_tags" VALUES(36,6);
INSERT INTO "place_tags" VALUES(36,12);
INSERT INTO "place_tags" VALUES(36,11);
INSERT INTO "place_tags" VALUES(37,7);
INSERT INTO "place_tags" VALUES(37,10);
INSERT INTO "place_tags" VALUES(37,11);
INSERT INTO "place_tags" VALUES(38,3);
INSERT INTO "place_tags" VALUES(38,1);
CREATE TABLE places (
    id            INTEGER PRIMARY KEY,
    city_id       INTEGER NOT NULL REFERENCES cities(id),
    category_id   INTEGER NOT NULL REFERENCES categories(id),
    name          TEXT NOT NULL,
    description   TEXT,
    lat           REAL NOT NULL,      -- широта (для расчёта расстояний и карты)
    lon           REAL NOT NULL,      -- долгота
    visit_minutes INTEGER NOT NULL,   -- сколько времени обычно нужно на посещение
    is_free       INTEGER NOT NULL DEFAULT 0,  -- 1 = бесплатно
    price_rub     INTEGER,            -- цена билета, NULL если неизвестна/бесплатно
    is_outdoor    INTEGER NOT NULL DEFAULT 0,  -- 1 = на улице (важно для погоды)
    open_time     TEXT,               -- например '10:00'
    close_time    TEXT,               -- например '18:00'
    closed_day    TEXT,               -- например 'Пн'
    website       TEXT
, area TEXT, metro TEXT, metro_walk_min INTEGER, transport_note TEXT, price_verified INTEGER NOT NULL DEFAULT 0);
INSERT INTO "places" VALUES(1,1,4,'Красная площадь','Главная площадь страны, исторический центр Москвы',55.7539,37.6208,60,1,0,1,NULL,NULL,NULL,NULL,'Центр: Кремль и Китай-город','Охотный Ряд',5,NULL,0);
INSERT INTO "places" VALUES(2,1,1,'Московский Кремль','Крепость с соборами, Оружейной палатой и Алмазным фондом',55.752,37.6175,180,0,1000,0,NULL,NULL,NULL,NULL,'Центр: Кремль и Китай-город','Александровский сад',3,NULL,0);
INSERT INTO "places" VALUES(3,1,2,'Собор Василия Блаженного','Символ Москвы, храм-музей на Красной площади',55.7525,37.6231,60,0,800,0,NULL,NULL,NULL,NULL,'Центр: Кремль и Китай-город','Китай-город',7,NULL,0);
INSERT INTO "places" VALUES(4,1,7,'ГУМ','Исторический универмаг на Красной площади',55.7547,37.6215,60,1,0,0,NULL,NULL,NULL,NULL,'Центр: Кремль и Китай-город','Охотный Ряд',7,NULL,0);
INSERT INTO "places" VALUES(5,1,5,'Большой театр','Главный театр оперы и балета страны',55.7601,37.6186,120,0,3000,0,NULL,NULL,NULL,NULL,'Центр: Кремль и Китай-город','Театральная',3,NULL,0);
INSERT INTO "places" VALUES(6,1,3,'Парк «Зарядье»','Современный парк рядом с Кремлём, парящий мост',55.7512,37.628,90,1,0,1,NULL,NULL,NULL,NULL,'Центр: Кремль и Китай-город','Китай-город',8,NULL,0);
INSERT INTO "places" VALUES(7,1,2,'Храм Христа Спасителя','Крупнейший кафедральный собор Москвы',55.7447,37.6055,60,1,0,0,NULL,NULL,NULL,NULL,'Центр: Арбат и Замоскворечье','Кропоткинская',5,NULL,0);
INSERT INTO "places" VALUES(8,1,1,'Третьяковская галерея (Лаврушинский пер.)','Крупнейшая коллекция русского искусства',55.7414,37.6208,150,0,800,0,NULL,NULL,NULL,NULL,'Центр: Арбат и Замоскворечье','Третьяковская',7,NULL,0);
INSERT INTO "places" VALUES(9,1,3,'Парк Горького','Центральный парк на набережной Москвы-реки',55.7287,37.6013,120,1,0,1,NULL,NULL,NULL,NULL,'Парк Горького и Воробьёвы горы','Парк культуры',7,NULL,0);
INSERT INTO "places" VALUES(10,1,4,'Старый Арбат','Пешеходная улица с сувенирами и кафе',55.7495,37.5905,60,1,0,1,NULL,NULL,NULL,NULL,'Центр: Арбат и Замоскворечье','Арбатская',3,NULL,0);
INSERT INTO "places" VALUES(11,1,3,'ВДНХ','Выставочный комплекс с фонтанами и павильонами',55.8261,37.6376,180,1,0,1,NULL,NULL,NULL,NULL,'ВДНХ','ВДНХ',5,NULL,0);
INSERT INTO "places" VALUES(12,1,6,'Воробьёвы горы','Смотровая площадка с видом на город и МГУ',55.7102,37.5532,60,1,0,1,NULL,NULL,NULL,NULL,'Парк Горького и Воробьёвы горы','Воробьёвы горы',12,NULL,0);
INSERT INTO "places" VALUES(13,1,6,'Москва-Сити','Деловой район небоскрёбов, смотровые площадки',55.7495,37.5385,90,0,1500,0,NULL,NULL,NULL,NULL,'Москва-Сити','Деловой центр',3,NULL,0);
INSERT INTO "places" VALUES(14,2,1,'Эрмитаж (Зимний дворец)','Один из крупнейших музеев мира',59.9398,30.3146,240,0,1000,0,NULL,NULL,NULL,NULL,'Дворцовая и Адмиралтейство','Адмиралтейская',10,NULL,0);
INSERT INTO "places" VALUES(15,2,4,'Дворцовая площадь','Главная площадь с Александрийской колонной',59.9391,30.3158,30,1,0,1,NULL,NULL,NULL,NULL,'Дворцовая и Адмиралтейство','Адмиралтейская',8,NULL,0);
INSERT INTO "places" VALUES(16,2,2,'Исаакиевский собор','Крупнейший собор города, колоннада со смотровой',59.9341,30.3061,90,0,500,0,NULL,NULL,NULL,NULL,'Дворцовая и Адмиралтейство','Адмиралтейская',10,NULL,0);
INSERT INTO "places" VALUES(17,2,4,'Медный всадник','Памятник Петру I на Сенатской площади',59.9364,30.3022,20,1,0,1,NULL,NULL,NULL,NULL,'Дворцовая и Адмиралтейство','Адмиралтейская',10,NULL,0);
INSERT INTO "places" VALUES(18,2,2,'Спас на Крови','Храм с уникальной мозаикой на канале Грибоедова',59.9401,30.3288,60,0,500,0,NULL,NULL,NULL,NULL,'Невский проспект','Невский проспект',8,NULL,0);
INSERT INTO "places" VALUES(19,2,4,'Невский проспект','Главная улица Петербурга',59.9343,30.3351,90,1,0,1,NULL,NULL,NULL,NULL,'Невский проспект','Невский проспект',1,NULL,0);
INSERT INTO "places" VALUES(20,2,2,'Петропавловская крепость','Историческое ядро города, основана в 1703 г.',59.95,30.3166,150,0,700,1,NULL,NULL,NULL,NULL,'Петроградская сторона','Горьковская',8,NULL,0);
INSERT INTO "places" VALUES(21,2,2,'Казанский собор','Собор с колоннадой на Невском проспекте',59.9342,30.3248,40,1,0,0,NULL,NULL,NULL,NULL,'Невский проспект','Невский проспект',5,NULL,0);
INSERT INTO "places" VALUES(22,2,3,'Летний сад','Старейший парк города со скульптурами',59.9446,30.3359,60,0,300,1,NULL,NULL,NULL,NULL,'Невский проспект','Гостиный двор',15,NULL,0);
INSERT INTO "places" VALUES(23,2,5,'Мариинский театр','Один из ведущих театров оперы и балета',59.9257,30.2958,120,0,3000,0,NULL,NULL,NULL,NULL,'Коломна (Мариинский)','Садовая',17,'Рядом также Сенная площадь и Спасская, пешком 15–20 мин',0);
INSERT INTO "places" VALUES(24,2,1,'Крейсер «Аврора»','Музей-корабль на Петроградской набережной',59.9553,30.3377,60,1,0,1,NULL,NULL,NULL,NULL,'Петроградская сторона','Горьковская',15,NULL,0);
INSERT INTO "places" VALUES(25,2,1,'Русский музей','Крупнейший музей русского искусства',59.9387,30.3322,150,0,500,0,NULL,NULL,NULL,NULL,'Невский проспект','Гостиный двор',10,NULL,0);
INSERT INTO "places" VALUES(26,2,3,'Петергоф','Дворцово-парковый ансамбль с фонтанами (за городом)',59.886,29.9086,300,0,1200,1,NULL,NULL,NULL,NULL,'Пригород (Петергоф)',NULL,NULL,'Метро нет: от м. Автово автобус/маршрутка, около 40 мин; летом можно на «Ракете» от Дворцовой набережной',0);
INSERT INTO "places" VALUES(27,2,7,'Дом Зингера (Дом книги)','Здание в стиле модерн с видом на Казанский собор',59.9358,30.3257,40,1,0,0,NULL,NULL,NULL,NULL,'Невский проспект','Невский проспект',1,NULL,0);
INSERT INTO "places" VALUES(28,3,1,'Казанский Кремль','Белокаменная крепость, объект Всемирного наследия ЮНЕСКО',55.7985,49.1062,150,1,0,1,NULL,NULL,NULL,NULL,'Кремль и Казанка','Кремлёвская',5,NULL,0);
INSERT INTO "places" VALUES(29,3,2,'Мечеть Кул-Шариф','Главная мечеть Татарстана на территории Кремля',55.7989,49.1052,40,1,0,0,NULL,NULL,NULL,NULL,'Кремль и Казанка','Кремлёвская',8,NULL,0);
INSERT INTO "places" VALUES(30,3,6,'Башня Сююмбике','Падающая башня Кремля, символ города',55.7993,49.1066,20,1,0,1,NULL,NULL,NULL,NULL,'Кремль и Казанка','Кремлёвская',8,NULL,0);
INSERT INTO "places" VALUES(31,3,4,'Улица Баумана','Пешеходная улица, центр туристической жизни',55.7881,49.1217,90,1,0,1,NULL,NULL,NULL,NULL,'Баумана и Кабан','Площадь Тукая',3,NULL,0);
INSERT INTO "places" VALUES(32,3,3,'Набережная озера Кабан','Прогулочная зона в центре города',55.787,49.113,60,1,0,1,NULL,NULL,NULL,NULL,'Баумана и Кабан','Площадь Тукая',8,NULL,0);
INSERT INTO "places" VALUES(33,3,4,'Старо-Татарская слобода','Исторический район с мечетями и татарской кухней',55.7835,49.1167,90,1,0,1,NULL,NULL,NULL,NULL,'Баумана и Кабан','Суконная слобода',10,NULL,0);
INSERT INTO "places" VALUES(34,3,2,'Богоявленский собор','Православный храм на улице Баумана',55.7887,49.1213,30,1,0,0,NULL,NULL,NULL,NULL,'Баумана и Кабан','Площадь Тукая',4,NULL,0);
INSERT INTO "places" VALUES(35,3,1,'Дворец земледельцев','Здание-«сказка» на площади Свободы, у Кремля',55.7957,49.1103,20,1,0,1,NULL,NULL,NULL,NULL,'Кремль и Казанка','Кремлёвская',8,NULL,0);
INSERT INTO "places" VALUES(36,3,3,'Парк Тысячелетия','Парк у Кремля с набережной Казанки',55.805,49.104,60,1,0,1,NULL,NULL,NULL,NULL,'Кремль и Казанка','Кремлёвская',12,NULL,0);
INSERT INTO "places" VALUES(37,3,6,'Семейный центр «Казан»','Здание-казан, смотровая площадка на набережной',55.8123,49.108,40,0,300,0,NULL,NULL,NULL,NULL,'Набережная Казанки','Кремлёвская',25,'Далеко от метро: удобнее такси или автобус от центра',0);
INSERT INTO "places" VALUES(38,3,1,'Национальный музей Республики Татарстан','История и культура Татарстана, в здании Кремля',55.7993,49.1056,90,0,400,0,NULL,NULL,NULL,NULL,'Кремль и Казанка','Кремлёвская',8,NULL,0);
CREATE TABLE route_items (
    id        INTEGER PRIMARY KEY,
    route_id  INTEGER NOT NULL REFERENCES routes(id) ON DELETE CASCADE,
    place_id  INTEGER NOT NULL REFERENCES places(id),
    day_number INTEGER NOT NULL DEFAULT 1,
    position  INTEGER NOT NULL,       -- порядок посещения внутри дня
    UNIQUE (route_id, day_number, position)
);
INSERT INTO "route_items" VALUES(1,1,2,1,1);
INSERT INTO "route_items" VALUES(2,1,4,1,2);
INSERT INTO "route_items" VALUES(3,1,1,1,3);
INSERT INTO "route_items" VALUES(4,1,3,1,4);
INSERT INTO "route_items" VALUES(5,1,6,1,5);
INSERT INTO "route_items" VALUES(6,2,2,1,1);
INSERT INTO "route_items" VALUES(7,2,4,1,2);
INSERT INTO "route_items" VALUES(8,2,1,1,3);
INSERT INTO "route_items" VALUES(9,2,3,1,4);
INSERT INTO "route_items" VALUES(10,2,6,1,5);
INSERT INTO "route_items" VALUES(11,2,5,2,1);
INSERT INTO "route_items" VALUES(12,2,7,2,2);
INSERT INTO "route_items" VALUES(13,2,8,2,3);
INSERT INTO "route_items" VALUES(14,2,10,2,4);
INSERT INTO "route_items" VALUES(15,3,6,1,1);
INSERT INTO "route_items" VALUES(16,3,1,1,2);
INSERT INTO "route_items" VALUES(17,3,4,1,3);
INSERT INTO "route_items" VALUES(18,3,10,1,4);
INSERT INTO "route_items" VALUES(19,3,7,1,5);
INSERT INTO "route_items" VALUES(20,3,12,1,6);
INSERT INTO "route_items" VALUES(21,3,9,2,1);
INSERT INTO "route_items" VALUES(22,4,14,1,1);
INSERT INTO "route_items" VALUES(23,4,15,1,2);
INSERT INTO "route_items" VALUES(24,4,16,1,3);
INSERT INTO "route_items" VALUES(25,4,17,1,4);
INSERT INTO "route_items" VALUES(26,4,22,1,5);
INSERT INTO "route_items" VALUES(27,5,14,1,1);
INSERT INTO "route_items" VALUES(28,5,15,1,2);
INSERT INTO "route_items" VALUES(29,5,16,1,3);
INSERT INTO "route_items" VALUES(30,5,17,1,4);
INSERT INTO "route_items" VALUES(31,5,22,1,5);
INSERT INTO "route_items" VALUES(32,5,18,2,1);
INSERT INTO "route_items" VALUES(33,5,27,2,2);
INSERT INTO "route_items" VALUES(34,5,21,2,3);
INSERT INTO "route_items" VALUES(35,5,19,2,4);
INSERT INTO "route_items" VALUES(36,5,20,2,5);
INSERT INTO "route_items" VALUES(37,5,23,3,1);
INSERT INTO "route_items" VALUES(38,5,25,3,2);
INSERT INTO "route_items" VALUES(39,5,24,3,3);
INSERT INTO "route_items" VALUES(40,6,16,1,1);
INSERT INTO "route_items" VALUES(41,6,14,1,2);
INSERT INTO "route_items" VALUES(42,6,18,1,3);
INSERT INTO "route_items" VALUES(43,6,21,1,4);
INSERT INTO "route_items" VALUES(44,6,23,2,1);
INSERT INTO "route_items" VALUES(45,6,27,2,2);
INSERT INTO "route_items" VALUES(46,6,25,2,3);
INSERT INTO "route_items" VALUES(47,7,38,1,1);
INSERT INTO "route_items" VALUES(48,7,30,1,2);
INSERT INTO "route_items" VALUES(49,7,28,1,3);
INSERT INTO "route_items" VALUES(50,7,29,1,4);
INSERT INTO "route_items" VALUES(51,7,35,1,5);
INSERT INTO "route_items" VALUES(52,7,32,1,6);
INSERT INTO "route_items" VALUES(53,7,34,1,7);
INSERT INTO "route_items" VALUES(54,8,38,1,1);
INSERT INTO "route_items" VALUES(55,8,30,1,2);
INSERT INTO "route_items" VALUES(56,8,28,1,3);
INSERT INTO "route_items" VALUES(57,8,29,1,4);
INSERT INTO "route_items" VALUES(58,8,35,1,5);
INSERT INTO "route_items" VALUES(59,8,32,1,6);
INSERT INTO "route_items" VALUES(60,8,34,1,7);
INSERT INTO "route_items" VALUES(61,8,33,2,1);
INSERT INTO "route_items" VALUES(62,8,31,2,2);
INSERT INTO "route_items" VALUES(63,8,36,2,3);
INSERT INTO "route_items" VALUES(64,8,37,2,4);
CREATE TABLE routes (
    id          INTEGER PRIMARY KEY,
    city_id     INTEGER NOT NULL REFERENCES cities(id),
    title       TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
, user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, is_popular INTEGER NOT NULL DEFAULT 0, description TEXT, days INTEGER, total_minutes INTEGER, cost_per_person_rub INTEGER);
INSERT INTO "routes" VALUES(1,1,'Москва за 1 день: сердце города','2026-11-18 18:09:32',NULL,1,'Кремль, Красная площадь, ГУМ и Зарядье: всё пешком, без долгих переходов.',1,466,1800);
INSERT INTO "routes" VALUES(2,1,'Москва на 2 дня','2026-11-18 18:09:32',NULL,1,'Центр и берега Москвы-реки: от Кремля до Арбата и Третьяковки.',2,904,5600);
INSERT INTO "routes" VALUES(3,1,'Москва бесплатно','2026-11-18 18:09:32',NULL,1,'Только бесплатные места: площади, парки, храмы и смотровая.',2,578,0);
INSERT INTO "routes" VALUES(4,2,'Санкт-Петербург за 1 день','2026-11-18 18:09:32',NULL,1,'Эрмитаж, Дворцовая площадь, Исаакий и Медный всадник рядом друг с другом.',1,475,1800);
INSERT INTO "routes" VALUES(5,2,'Санкт-Петербург на 3 дня','2026-11-18 18:09:32',NULL,1,'Три района города: Дворцовый, Невский и Петроградская сторона.',3,1254,6500);
INSERT INTO "routes" VALUES(6,2,'Петербург в дождь','2026-11-18 18:09:32',NULL,1,'Музеи, соборы и театр: всё в помещении.',2,799,5500);
INSERT INTO "routes" VALUES(7,3,'Казань за 1 день','2026-11-18 18:09:32',NULL,1,'Кремль с мечетью Кул-Шариф и башней Сююмбике, пешком по центру.',1,444,400);
INSERT INTO "routes" VALUES(8,3,'Казань на 2 дня','2026-11-18 18:09:32',NULL,1,'Кремль, улица Баумана, Старо-Татарская слобода и набережные.',2,763,700);
CREATE TABLE tags (
    id       INTEGER PRIMARY KEY,
    name     TEXT NOT NULL UNIQUE,
    keywords TEXT NOT NULL      -- по каким кусочкам слов искать в тексте анкеты (через запятую)
);
INSERT INTO "tags" VALUES(1,'история','истори,древн,крепост');
INSERT INTO "tags" VALUES(2,'архитектура','архитектур,здани,дворц');
INSERT INTO "tags" VALUES(3,'музеи','музе,галере,выставк,искусств');
INSERT INTO "tags" VALUES(4,'религия','храм,собор,мечет,церк,религ');
INSERT INTO "tags" VALUES(5,'парки и природа','парк,природ,зелен');
INSERT INTO "tags" VALUES(6,'вода и набережные','набережн,река,реки,озер,озёр,водн');
INSERT INTO "tags" VALUES(7,'виды и панорамы','виды,панорам,высот,смотров');
INSERT INTO "tags" VALUES(8,'театр и музыка','театр,опер,балет,музык');
INSERT INTO "tags" VALUES(9,'шопинг','шопинг,магазин,покупк,сувенир');
INSERT INTO "tags" VALUES(10,'современное','современн,небоскр');
INSERT INTO "tags" VALUES(11,'с детьми','дети,детьми,детей,ребён,ребен,семейн');
INSERT INTO "tags" VALUES(12,'прогулки','прогулк,гуля,пешеходн');
CREATE TABLE trip_requests (
    id               INTEGER PRIMARY KEY,
    user_id          INTEGER REFERENCES users(id) ON DELETE SET NULL,
    city_id          INTEGER REFERENCES cities(id),
    where_text       TEXT NOT NULL,          -- что человек вписал в «Куда поедете»
    duration_text    TEXT,                   -- «5 дней» как введено
    days             INTEGER,                -- разобрано из текста
    hours_per_day    REAL,
    budget_rub       INTEGER,
    people           INTEGER DEFAULT 1,
    preferences_text TEXT,
    route_id         INTEGER REFERENCES routes(id) ON DELETE SET NULL,   -- созданный маршрут
    created_at       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE users (
    id            INTEGER PRIMARY KEY,
    first_name    TEXT NOT NULL,
    last_name     TEXT NOT NULL,
    birth_date    TEXT,                      -- необязательно, как в форме
    contact       TEXT NOT NULL,             -- телефон или email
    password_hash TEXT NOT NULL,             -- только хеш (bcrypt/argon2), никогда сам пароль
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_places_city ON places(city_id);
CREATE INDEX idx_places_category ON places(category_id);
CREATE INDEX idx_dist_a ON place_distances(place_a, walk_min);
CREATE VIEW nearby_places AS
SELECT d.place_a, pa.name AS from_name, d.place_b, pb.name AS to_name, d.distance_km, d.walk_min
FROM place_distances d
JOIN places pa ON pa.id=d.place_a
JOIN places pb ON pb.id=d.place_b
WHERE d.walk_min <= 20;
CREATE VIEW route_legs AS
SELECT r.route_id, r.day_number, r.position, pa.name AS from_name, pb.name AS to_name, d.distance_km, d.walk_min
FROM route_items r
JOIN route_items n ON n.route_id=r.route_id AND n.day_number=r.day_number AND n.position=r.position+1
JOIN place_distances d ON d.place_a=r.place_id AND d.place_b=n.place_id
JOIN places pa ON pa.id=r.place_id
JOIN places pb ON pb.id=n.place_id;
CREATE UNIQUE INDEX idx_users_contact ON users(lower(contact));
CREATE INDEX idx_trip_requests_user ON trip_requests(user_id);
CREATE INDEX idx_routes_user ON routes(user_id);
CREATE INDEX idx_routes_popular ON routes(is_popular);
CREATE VIEW popular_routes AS
SELECT r.id AS route_id, r.title, ci.name AS city, r.days, r.total_minutes,
       r.cost_per_person_rub, r.description,
       (SELECT count(*) FROM route_items i WHERE i.route_id = r.id) AS places_count
FROM routes r JOIN cities ci ON ci.id = r.city_id
WHERE r.is_popular = 1;
CREATE VIEW route_details AS
SELECT i.route_id, r.title, i.day_number, i.position,
       p.id AS place_id, p.name, c.name AS category, p.description,
       p.lat, p.lon, p.visit_minutes, p.price_rub, p.metro, p.metro_walk_min
FROM route_items i
JOIN routes r ON r.id = i.route_id
JOIN places p ON p.id = i.place_id
JOIN categories c ON c.id = p.category_id;
COMMIT;
