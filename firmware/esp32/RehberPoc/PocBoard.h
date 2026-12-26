#pragma once
// The board this build is for (Config.h REHBER_BOARD_V13): the pins and helpers of one namespace, as poc_board.
#include "Config.h"
#include "../../poc/EspCamBoard.h"
#include "../../poc/XiaoS3Board.h"
#include "../../poc/AnaKart14.h"
#if REHBER_BOARD_V14
namespace poc_board = rehber::poc::anakart14;
#elif REHBER_BOARD_V13
namespace poc_board = rehber::poc::xiaos3;
#else
namespace poc_board = rehber::poc::espcam;
#endif
