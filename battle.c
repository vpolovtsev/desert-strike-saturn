#include "battle.h"
Match game;
char *factions[] = {"Sundown Union", "Aurelian Court", "Marrow Choir"};
char *locales[] = {"Copper Mesa", "The Gilded Vault", "Suture Fen"};
const Unit units[3][3] = {{{"Spur Rider", "Mounted scout / double shot", 3, 7, 2, 22, 22, 1},
                           {"Tin Mule", "Hauler / plated hide", 5, 15, 3, 27, 30, 2},
                           {"Rail Hound", "Long rifle / siege bonus", 6, 8, 4, 47, 39, 2}},
                          {{"Halo Guard", "Glaive / opening shield", 5, 10, 3, 25, 25, 2},
                           {"Vesper Harp", "Arc / jumps to two neighbors", 7, 10, 3, 36, 33, 2},
                           {"Crown Lance", "Prism / charged critical", 9, 17, 5, 44, 43, 2}},
                          {{"Tick Twins", "Two hatchlings per cell", 2, 3, 1, 12, 19, 1},
                           {"Briar Eel", "Acid spit / regeneration", 3, 7, 2, 27, 26, 1},
                           {"Blister Pod", "Burst / sacrificial splash", 3, 5, 6, 12, 22, 1}}};
const Point heading[8] = {{8, 0}, {6, 6}, {0, 8}, {-6, 6}, {-8, 0}, {-6, -6}, {0, -8}, {6, -6}};
Point cell(int side, int c, int r) {
    Point p = {54 + c * 16, 8 + r * 16};
    if (side)
        p.u = LENGTH - p.u;
    return p;
}
Point building(int side, int tier) {
    Point p = {tier == 0 ? 42 : tier == 1 ? 23 : 7, WIDTH / 2};
    if (side)
        p.u = LENGTH - p.u;
    return p;
}
static int sq(Point a, Point b) {
    int u = a.u - b.u, v = a.v - b.v;
    return u * u + v * v;
}
static int mag(int a) { return a < 0 ? -a : a; }
int occupied(int s, int c, int r) {
    for (int i = 0; i < game.slots[s]; i++) {
        Slot p = game.roster[s][i];
        if (p.column == c && p.row == r)
            return 1;
    }
    return 0;
}
static void deploy(void) {
    for (int s = 0; s < 2; s++) {
        game.count[s] = 0;
        for (int i = 0; i < game.slots[s]; i++) {
            Slot slot = game.roster[s][i];
            int race = game.race[s], k = slot.kind;
            int copies = race == 2 && k == 0 ? 2 : 1;
            for (int n = 0; n < copies; n++) {
                Vehicle v = {0};
                v.position = cell(s, slot.column, slot.row);
                if (copies == 2)
                    v.position.v += n ? 3 : -3;
                v.kind = k;
                v.hp = units[race][k].hp;
                v.facing = s * 4;
                v.shield = race == 1 && k == 0 ? 4 : 0;
                v.aim = v.position;
                game.field[s][game.count[s]++] = v;
            }
        }
    }
}
char *buy(int s, int c, int r, int k) {
    if (game.fighting || c < 0 || c >= COLUMNS || r < 0 || r >= ROWS || k < 0 || k >= 3)
        return "Unavailable";
    if (occupied(s, c, r))
        return "Position occupied";
    int cost = units[game.race[s]][k].cost;
    if (game.credits[s] < cost)
        return "Need more requisition";
    Slot p = {c, r, k};
    game.roster[s][game.slots[s]++] = p;
    game.credits[s] -= cost;
    deploy();
    return "Formation reinforced";
}
int price(int s, int item) {
    return item == 2 ? 6 + 3 * game.income[s] : 4 + 2 * item + 2 * game.fort[s][item].level;
}
char *improve(int s, int item) {
    if (game.fighting || item < 0 || item > 2)
        return "Unavailable";
    int level = item == 2 ? game.income[s] : game.fort[s][item].level;
    if (level >= 3)
        return "Maximum level";
    int cost = price(s, item);
    if (game.credits[s] < cost)
        return "Need more requisition";
    game.credits[s] -= cost;
    if (item == 2)
        game.income[s]++;
    else {
        Defense *d = &game.fort[s][item];
        d->level++;
        d->hp = 7 + item * 4 + 4 * d->level;
    }
    return item == 2 ? "Round income increased" : "Defense upgraded and restored";
}
void newMatch(int race, int locale) {
    static const Match empty = {0};
    game = empty;
    game.race[0] = race;
    game.race[1] = locale;
    game.wave = 1;
    for (int s = 0; s < 2; s++) {
        game.base[s] = 24;
        game.credits[s] = 16;
        for (int t = 0; t < 2; t++) {
            game.fort[s][t].level = 1;
            game.fort[s][t].hp = 11 + 4 * t;
        }
        buy(s, 2, 1, 0);
        /* Same starting budget; cheaper armies have more room to expand. */
        buy(s, 1, 3, 0);
    }
}
static void enemyShop(void) {
    int s = 1, w = game.wave;
    if (w % 4 == 0)
        improve(s, 2);
    if (w % 3 == 0)
        improve(s, (w / 3) % 2);
    for (int i = 0; i < CAPACITY; i++) {
        int n = (w * 7 + i * 3) % CAPACITY, c = n % COLUMNS, r = n / COLUMNS;
        if (occupied(s, c, r))
            continue;
        int k = (w + i) % 3;
        if (units[game.race[s]][k].cost > game.credits[s])
            k = 0;
        if (units[game.race[s]][k].cost > game.credits[s])
            break;
        buy(s, c, r, k);
        if (i >= 1)
            break;
    }
}
static int dir(int u, int v) {
    if (mag(u) > 2 * mag(v))
        return u > 0 ? 0 : 4;
    if (mag(v) > 2 * mag(u))
        return v > 0 ? 2 : 6;
    return u >= 0 ? (v >= 0 ? 1 : 7) : (v >= 0 ? 3 : 5);
}
static Point advance(Vehicle *v, Point goal) {
    Point p = v->position;
    int du = goal.u - p.u, dv = goal.v - p.v;
    int a = mag(du), b = mag(dv), su = (du > 0) - (du < 0), sv = (dv > 0) - (dv < 0);
    if (a >= b) {
        p.u += su;
        v->stepError += b;
        if (v->stepError >= a) {
            p.v += sv;
            v->stepError -= a;
        }
    } else {
        p.v += sv;
        v->stepError += a;
        if (v->stepError >= b) {
            p.u += su;
            v->stepError -= b;
        }
    }
    return p;
}
static int closest(int s, Point p) {
    int best = -1, dist = 0;
    for (int j = 0; j < game.count[s]; j++) {
        Vehicle *v = &game.field[s][j];
        if (v->hp <= 0)
            continue;
        int d = sq(p, v->position);
        if (best < 0 || d < dist) {
            best = j;
            dist = d;
        }
    }
    return best;
}
static void hitUnit(int s, int i, int target, int *damage) {
    Vehicle *v = &game.field[s][i];
    int race = game.race[s], k = v->kind;
    const Unit *unit = &units[race][k];
    int power = unit->power;
    if (race == 1 && k == 2 && v->volleys % 3 == 0)
        power += 4;
    damage[target] += power;
    if (race == 0 && k == 0 && (v->volleys & 1))
        v->cooldown = 6;
    if ((race == 1 && k == 1) || (race == 2 && k == 2)) {
        int arcs = 0;
        for (int j = 0; j < game.count[1 - s]; j++) {
            Vehicle *other = &game.field[1 - s][j];
            if (j == target || other->hp <= 0 ||
                sq(v->aim, other->position) > (race == 1 ? 400 : 225))
                continue;
            damage[j] += race == 1 ? 3 : 4;
            if (race == 1 && ++arcs == 2)
                break;
        }
    }
}
/* Resolve damage after targeting so a simultaneous volley is fair to both sides. */
void battle(void) {
    int damage[2][MAX_UNITS] = {{0}}, siege[2][3] = {{0}}, alive = 0;
    Point next[2][MAX_UNITS];
    game.tick++;
    if (game.noticeTime)
        game.noticeTime--;
    for (int s = 0; s < 2; s++) {
        int enemy = 1 - s, tier = game.fort[enemy][0].hp > 0   ? 0
                                  : game.fort[enemy][1].hp > 0 ? 1
                                                               : 2;
        for (int t = 0; t < 2; t++) {
            Defense *d = &game.fort[s][t];
            if (d->flash)
                d->flash--;
            if (d->hp <= 0)
                continue;
            if (d->cooldown) {
                d->cooldown--;
                continue;
            }
            Point p = building(s, t);
            int j = closest(enemy, p);
            int range = 30 + 8 * t + 4 * d->level;
            if (j >= 0 && sq(p, game.field[enemy][j].position) <= range * range) {
                d->aim = game.field[enemy][j].position;
                damage[enemy][j] += d->level + t;
                d->cooldown = 32;
                d->flash = 5;
            }
        }
        for (int i = 0; i < game.count[s]; i++) {
            Vehicle *v = &game.field[s][i];
            next[s][i] = v->position;
            if (v->hp <= 0) {
                if (v->flash)
                    v->flash--;
                continue;
            }
            int race = game.race[s], k = v->kind;
            const Unit *unit = &units[race][k];
            if (v->cooldown)
                v->cooldown--;
            if (v->flash)
                v->flash--;
            if (race == 2 && k == 1 && !(game.tick % 65) && v->hp < unit->hp)
                v->hp++;
            int j = closest(enemy, v->position);
            Point goal = j < 0 ? building(enemy, tier) : game.field[enemy][j].position;
            int du = goal.u - v->position.u, dv = goal.v - v->position.v;
            if (du || dv)
                v->facing = dir(du, dv);
            if (sq(v->position, goal) > unit->range * unit->range) {
                if (!(game.tick % unit->pace))
                    next[s][i] = advance(v, goal);
            } else if (!v->cooldown) {
                v->aim = goal;
                v->flash = 6;
                v->cooldown = unit->delay;
                v->volleys++;
                if (j >= 0)
                    hitUnit(s, i, j, damage[enemy]);
                else {
                    siege[enemy][tier] += unit->power + (race == 0 && k == 2 ? 3 : 0);
                    damage[s][i] += 90;
                }
                if (race == 2 && k == 2)
                    damage[s][i] += 90;
            }
        }
    }
    for (int s = 0; s < 2; s++) {
        for (int i = 0; i < game.count[s]; i++) {
            Vehicle *v = &game.field[s][i];
            if (v->hp <= 0)
                continue;
            int hit = damage[s][i], absorb = v->shield < hit ? v->shield : hit;
            v->shield -= absorb;
            hit -= absorb;
            if (hit > 1 && game.race[s] == 0 && v->kind == 1)
                hit--;
            v->position = next[s][i];
            v->hp -= hit;
            alive += v->hp > 0;
        }
        for (int t = 0; t < 2; t++) {
            Defense *d = &game.fort[s][t];
            if (d->hp <= 0)
                continue;
            d->hp -= siege[s][t];
            if (d->hp <= 0) {
                game.noticeValue = (t + 1) * 2 + d->level * 2;
                game.credits[1 - s] += game.noticeValue;
                game.noticeTier = t;
                game.noticeWinner = 1 - s;
                game.noticeTime = 150;
            }
        }
        game.base[s] -= siege[s][2];
    }
    if (game.base[0] <= 0 || game.base[1] <= 0)
        game.fighting = 0;
    else if (!alive) {
        game.wave++;
        game.fighting = 0;
        for (int s = 0; s < 2; s++)
            game.credits[s] += 6 + 2 * game.income[s];
        enemyShop();
        deploy();
    }
}
