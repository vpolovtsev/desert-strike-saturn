#ifndef TYPOGRAPHY_H
#define TYPOGRAPHY_H

/* Coordinates are native screen pixels; y is the top of the face's line box.
   A field owns its width, including on a later shorter or empty message. */
enum UiFace { UI_BODY, UI_TITLE, UI_LABEL, UI_VALUE, UI_HINT, UI_ALERT };
enum UiAlign { UI_LEFT, UI_CENTER, UI_RIGHT };
void uiText(int x,int y,int width,int face,int align,const char *text);
void uiNumber(int x,int y,int width,int value,int face);
void uiTypeReset(void);

#endif
