#pragma bank 255
#define PANEL_RENDERER
#include "states/starship_window.h"
#include "states/flight_deck.h"
#include "states/deck_font.h"
#include "states/flight_log.h"
#include "input.h"

UBYTE deck_replay, deck_mission, deck_frozen;
UWORD deck_code;
static UBYTE loaded, page_id, focus, digit, task, lesson, first_perfect;
static UWORD number;
static const char * const menu[]={"FLIGHT SCHOOL","MISSIONS","CHALLENGE CODE","ENDURANCE","PILOT LOG","LAST REPLAY"};
static const char * const names[]={"NOMINAL RETURN","LONG CROSSING","CROSS DRIFT","LOW RESERVE","LATE IGNITION","TWO ENGINES","DEAD CENTER","FINAL APPROACH"};
static const char * const brief[]={"HOLD A AT BURN","STEER EARLY","CANCEL DRIFT","SAVE YOUR FUEL","BURN AT ALT 40","BURN AT ALT 72","AIM WITHIN 4 PX","CENTER AND BRAKE"};
static const char * const goal[]={"ALIGN THE SHIP","BRAKE TO 26","STOP THE DRIFT"};
static const char * const tip[]={"AUTO A / TAP B","A BURN THEN B","COUNTERSTEER"};
static const UBYTE offset[]={112,139,31,115,98,108,120,137};
static const BYTE drift[]={0,0,-7,0,0,0,0,7};
static const UBYTE reserve[]={180,180,164,112,165,173,150,116};

/* Tile 160 is blank. 39 white and cyan glyphs, gold digits and keys. */
#define WHITE 160
#define BLUE 199
#define GOLD 238
static UBYTE line[20];
static void clear(void) {
    UBYTE i;
    for(i=0;i<20;i++) line[i]=WHITE;
}
static void text_at(UBYTE x,const char *s,UBYTE color) {
    UBYTE c;
    while(*s && x<20) {
        c=*s++;
        line[x++]=color+(c==' '?0:c=='%'?37:c=='/'?38:c<'A'?c-'0'+1:c-'A'+11);
    }
}
static void digits(UBYTE right, UWORD n, UBYTE width, UBYTE color) {
    do {
        line[right--]=color+(color==GOLD?0:1)+n%10;
        n/=10;
    } while(--width);
}
static void value(UBYTE right,UWORD n,UBYTE color) {
    digits(right,n,n>=1000?4:n>=100?3:n>=10?2:1,color);
}
static void row(UBYTE y) {
    set_win_tiles(0,y,20,1,line);
    clear();
}
static void caption(UBYTE y,const char *s,UBYTE color) {
    text_at(1,s,color);row(y);
}
static void screen(UBYTE rows) {
    UBYTE i;
    HIDE_WIN;
    VBK_REG=VBK_BANK_1;
    set_bkg_data(160,sizeof(font_tiles)/16,font_tiles);
    for(i=0;i<20;i++) line[i]=0x8f;
    for(i=0;i<rows;i++) set_win_tiles(0,i,20,1,line);
    VBK_REG=VBK_BANK_0;
    clear();
    for(i=0;i<rows;i++) row(i);
    for(i=0;i<20;i++) line[i]=251;
    row(0);
    ui_set_pos(0,144-rows*8);
}
static void keys(UBYTE y,const char *label) {
    line[1]=249; text_at(3,label,WHITE);
    line[13]=250;text_at(15,"BACK",WHITE);row(y);
}
static void item(UBYTE i) {
    if(i==focus) line[1]=248;
    text_at(3,menu[i],WHITE);
    row(2+i);
}
static void code_row(void) {
    digits(11,number,4,WHITE);
    line[8+digit]=GOLD+(line[8+digit]-WHITE-1);
    row(4);
}
static void draw(UBYTE between) {
    UBYTE i;
    screen(10);
    if(!page_id) {
        caption(1,"FLIGHT DECK",BLUE);
        for(i=0;i<6;i++) item(i);
        keys(9,"SELECT");
    } else if(page_id==1) {
        text_at(1,"SCHOOL",BLUE);digits(15,lesson,1,GOLD);text_at(16,"/3",BLUE);row(1);
        caption(3,goal[lesson-1],WHITE);
        caption(5,tip[lesson-1],BLUE);
        if(!between) caption(7,"L/R  LESSON",BLUE);
        keys(9,"FLY");
    } else if(page_id==2) {
        text_at(1,"MISSION",BLUE);digits(10,task,2,GOLD);
        text_at(11,"/08",BLUE);row(1);
        caption(3,names[task-1],WHITE);caption(4,brief[task-1],BLUE);
        if(task<=flight_log.unlocked) {
            text_at(1,"BEST",BLUE);value(8,flight_log.mission_best[task-1]/10,WHITE);
            text_at(9,"%",WHITE);row(6);
        } else caption(6,"LOCKED",BLUE);
        if(!between) caption(7,"L/R  MISSION",BLUE);
        keys(9,task<=flight_log.unlocked?"LAUNCH":"LOCKED");
    } else if(page_id==3) {
        caption(1,"CHALLENGE CODE",BLUE);code_row();
        caption(6,"L/R  PICK DIGIT",BLUE);caption(7,"U/D  CHANGE",BLUE);
        keys(9,number?"LAUNCH":"USE 0001");
    } else if(page_id==4) {
        caption(1,"ENDURANCE",BLUE);caption(3,"HARD / LESS FUEL",WHITE);
        caption(5,"CATCH TO ADVANCE",BLUE);caption(6,"MISS ENDS RUN",BLUE);
        keys(9,"START");
    } else if(page_id==5) {
        caption(1,"PILOT LOG",BLUE);
        text_at(1,"NORMAL",WHITE);value(16,flight_log.best[0]/10,GOLD);text_at(17,"%",WHITE);row(3);
        text_at(1,"HARD",WHITE);value(16,flight_log.best[1]/10,GOLD);text_at(17,"%",WHITE);row(4);
        text_at(1,"TOP STREAK",WHITE);value(17,flight_log.streak,GOLD);row(5);
        text_at(1,"CATCHES",WHITE);
        if (flight_log.catches>999UL) digits(17,flight_log.catches>65535UL?65535u:(UWORD)flight_log.catches,flight_log.catches>9999UL?5:4,GOLD);
        else value(17,(UWORD)flight_log.catches,GOLD);
        row(6);
        text_at(1,"MISSIONS",WHITE);digits(15,flight_log.unlocked-1+(flight_log.mission_best[7]!=0),1,GOLD);text_at(16,"/8",WHITE);row(7);
        keys(9,"OK");
    } else {
        caption(1,"FLIGHT RECORDER",BLUE);
        if(flight_log.ticks) {
            caption(3,flight_log.mode?"HARD":"NORMAL",WHITE);
            text_at(1,"FLIGHT TICKS",BLUE);digits(17,flight_log.ticks,4,WHITE);row(5);
            caption(6,"SELECT  FREEZE",BLUE);caption(7,"RIGHT   STEP",BLUE);keys(9,"WATCH");
        } else {
            caption(4,"NO CATCH YET",WHITE);keys(9,"OK");
        }
    }
    SHOW_WIN;
}
static void finish(UBYTE choice) {
    M(CHOICE)=choice;M(PANEL)=0;
}
static void load(void) {
    if(!loaded) {
        flight_log_load();loaded=1;
        M(BEST_NORMAL)=flight_log.best[0];M(BEST_HARD)=flight_log.best[1];
    }
}
static void pick(void) {
    deck_mission=deck_replay=0;deck_code=0;
    M(MODE)=1;M(TOWER_SIDE)=1;
    if(page_id==1) {deck_code=11000u+lesson;M(MODE)=0;}
    if(page_id==2) {deck_mission=task;M(TOWER_SIDE)=task&1;M(MODE)=task>2;}
    if(page_id==3) {deck_code=number;M(TOWER_SIDE)=number&1;}
    if(page_id==4) deck_code=10001;
    if(page_id==6) {
        deck_replay=1;deck_mission=flight_log.mission;deck_code=flight_log.code;
        M(MODE)=flight_log.mode;M(TOWER_SIDE)=flight_log.side;
    }
    finish(1);
}
void deck_retry(void) BANKED {
    if(deck_code>=12001 && !deck_replay) deck_code=12001;
    if(deck_code>10000 && deck_code<11000 && !deck_replay) {
        deck_code=10001;M(TOWER_SIDE)=1;
    }
}
void deck_command(UBYTE id,UBYTE fresh,UBYTE key) BANKED {
    UBYTE i,old;
    UWORD place;
    load();
    if(id==PANEL_STANDARD) {
        deck_mission=deck_replay=0;deck_code=12001;finish(1);return;
    }
    if(id==PANEL_RECORD) {
        M(TEMP)=0;
        if(!deck_replay) {
            if(M(PERFECT) && (!first_perfect || (M(STREAK)+1)%5==0)) {
                M(TEMP)=1;first_perfect=1;
            }
            i=deck_mission && deck_mission<8?deck_mission+1:flight_log.unlocked;
            flight_log_commit(M(SCORE),M(STREAK)<999?M(STREAK)+1:999,i);
        }
        finish(1);return;
    }
    if(id==PANEL_ADVANCE) {
        if(!fresh) {
            if(key&J_B) finish(0);
            else if(key&(J_A|J_START)) finish(1);
            return;
        }
        if(deck_replay || deck_mission==8 || deck_code==11003 ||
           (deck_code && deck_code<10000)) {finish(0);return;}
        if(deck_mission) {++deck_mission;M(MODE)=deck_mission>2;}
        if(deck_code && deck_code!=10999 && deck_code!=12999) ++deck_code;
        M(TOWER_SIDE)^=1;
        if(deck_mission || (deck_code>=11001 && deck_code<=11003)) {
            task=deck_mission;lesson=(UBYTE)(deck_code-11000);
            page_id=task?2:1;draw(1);return;
        }
        finish(1);return;
    }
    if(fresh) {
        M(CURSOR_CUE)=0;
        page_id=focus=digit=0;task=flight_log.unlocked;lesson=1;
        if(!number) number=1729;
        draw(0);return;
    }
    if(key & (J_UP|J_DOWN|J_LEFT|J_RIGHT)) M(CURSOR_CUE)=1;
    if(key & J_B) {
        if(page_id) {page_id=0;draw(0);}
        else finish(0);
    } else if(key & (J_A|J_START)) {
        if(!page_id) {page_id=focus+1;draw(0);}
        else if(page_id==5 || (page_id==6 && !flight_log.ticks)) {page_id=0;draw(0);}
        else if(page_id==2 && task>flight_log.unlocked) return;
        else if(page_id==3 && !number) {number=1;code_row();}
        else pick();
    } else if(!page_id && (key&(J_UP|J_DOWN))) {
        old=focus;focus=(focus+((key&J_UP)?5:1))%6;item(old);item(focus);
    } else if(page_id==3 && (key&(J_LEFT|J_RIGHT|J_UP|J_DOWN))) {
        if(key&(J_LEFT|J_RIGHT)) digit=(digit+((key&J_LEFT)?3:1))&3;
        else {
            place=digit==0?1000:digit==1?100:digit==2?10:1;
            i=(number/place)%10;
            number=number-i*place+((i+((key&J_UP)?1:9))%10)*place;
        }
        code_row();
    } else if(key&(J_LEFT|J_RIGHT)) {
        if(page_id==1) lesson=(lesson+((key&J_LEFT)?1:0))%3+1;
        else if(page_id==2) task=(task+((key&J_LEFT)?6:0))%8+1;
        else return;
        draw(0);
    }
}

void deck_start(void) BANKED {
    UBYTE i;
    UWORD seed;
    if(deck_mission) {
        i=deck_mission-1;
        M(X)=offset[i]*16;M(VX)=drift[i];M(FUEL)=reserve[i];
        M(Y)=176*16;
    } else if(deck_code && deck_code<10000) {
        /* Every starting condition is derived from the displayed decimal code. */
        seed=deck_code*25173u+13849u;
        M(X)=(92+(seed%47))*16;
        M(VX)=(INT16)((seed>>5)%15)-7;
        M(FUEL)=119+((seed>>9)%59);
        M(Y)=(140+(deck_code%72))*16;
    } else if(deck_code>=12001 || (deck_code>10000 && deck_code<11000)) {
        /* Leg number travels with the recording, independent of session streak. */
        seed=deck_code-(deck_code>=12001 ? 12001 : 10001);
        i=seed>12 ? 12 : seed;
        if(seed) {
            M(Y)=(128+i*9+(seed*13u)%24)*16;
            M(X)=(94+(seed*23u)%42)*16;
            M(VY) = 9u + (i >> 1);
        } else if(deck_code==10001) M(Y)=156*16;
        M(FUEL)=(M(MODE)?102:116)-i*(M(MODE)?3:4);
        M(VX) = (M(MODE) ? 2u : 0u) + ((i + 1u) >> 1);
        if(seed&1) M(VX)=-(INT16)M(VX);
    } else if(deck_code>=11001) {
        M(Y)=deck_code==11002?344*16:240*16;
        M(X)=deck_code==11002?62*16:108*16;
        if(deck_code==11003) M(VX)=6;
    }
    M(PREV_Y)=M(Y);
    deck_frozen=0;
    if(deck_replay) flight_log_rewind();
    else flight_log_begin(M(MODE),M(TOWER_SIDE),deck_mission,deck_code);
}

void deck_report(void) BANKED {
    UBYTE end=deck_replay || deck_mission==8 || deck_code==11003 || (deck_code && deck_code<10000);
    screen(10);
    if(deck_replay) text_at(1,"REPLAY",BLUE);
    else if(deck_mission) {text_at(1,"MISSION",BLUE);digits(10,deck_mission,2,WHITE);}
    else if(deck_code>=12001) {text_at(1,"FLIGHT",BLUE);digits(10,deck_code-12000,3,WHITE);}
    else if(deck_code>=11001) {text_at(1,"SCHOOL",BLUE);digits(8,deck_code-11000,1,WHITE);}
    else if(deck_code>10000) {text_at(1,"LEG",BLUE);digits(7,deck_code-10000,3,WHITE);}
    else if(deck_code) {text_at(1,"CODE",BLUE);digits(9,deck_code,4,WHITE);}
    else text_at(1,M(PERFECT)?"PERFECT":(M(VY)>5 || M(ABS_VX)>3)?"ROUGH CATCH":"CONTROLLED",BLUE);
    value(17,M(SCORE)/10,GOLD);text_at(18,"%",WHITE);row(1);
    text_at(1,"AIM",BLUE);text_at(7,"SOFT",BLUE);text_at(14,"FUEL",BLUE);row(3);
    value(3,M(ALIGN_SCORE),WHITE);value(9,M(SOFT_SCORE),WHITE);value(16,M(FUEL_SCORE),WHITE);row(4);
    text_at(1,"DOWN",BLUE);digits(7,M(SPEED),2,WHITE);
    text_at(10,"SIDE",BLUE);digits(17,M(ABS_VX)*60/16,2,WHITE);row(6);
    if(deck_mission==8) caption(7,"MISSIONS COMPLETE",BLUE);
    else if(deck_code && deck_code<10000) {
        text_at(1,"POINTS",BLUE);value(10,M(SCORE),WHITE);
        text_at(11,"LEFT",BLUE);value(18,M(FUEL),WHITE);row(7);
    }
    else {
        text_at(1,"BEST",BLUE);value(8,(M(MODE)?M(BEST_HARD):M(BEST_NORMAL))/10,WHITE);
        text_at(9,"%",WHITE);
        if(!deck_replay) {
            if(deck_code>=12001 || (deck_code>10000 && deck_code<11000))
                text_at(11,"NEXT",BLUE);
            else text_at(11,"RUN",BLUE);
            value(18,M(STREAK)+(deck_code>=12001 || (deck_code>10000 && deck_code<11000)),WHITE);
        }
        row(7);
    }
    line[1]=249;text_at(3,end?"TITLE":"NEXT",WHITE);
    line[10]=250;text_at(12,"OPTIONS",WHITE);row(9);SHOW_WIN;
}
