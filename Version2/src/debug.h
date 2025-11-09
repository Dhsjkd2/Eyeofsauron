/*
Utilises the server library to send debug information to a client. Allows robot to send debug information on the fly + streaming camera feeds

Should be disabled during gameplay for performance reasons.

Exposed API to cancel the debug thread + free resources is available.
*/

#pragma once


void init_debug(); // Sets up debug server + spawns debug thread

void cancel_debug(); // Cancels debug thread + frees resources