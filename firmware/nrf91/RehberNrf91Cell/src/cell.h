#ifndef REHBER_CELL_H
#define REHBER_CELL_H
#include "NrfCellWire.h"
/* All methods except cancellation are owned by exactly one worker thread.
 * Caller consumes/copies reply before reusing either buffer. */
void cell_execute(const struct rc_frame *request,struct rc_frame *response);
void cell_cancel(void);
void cell_cleanup(void);
void cell_idle(void);
#endif
