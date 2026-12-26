#pragma once

#include "CoreMinimal.h"

// Editor checks only. NH17 portico.py has two lateral flights and a solid front parapet.
namespace NewHermitageTestRoute
{
	inline constexpr float Yaw = 52.835733f;
	// Local (-9.60, 7.69) is on the streamed pavement. Map travel starts
	// on permanent PQuay at (-9.60, 14.40), then crosses the kerb on foot.
	inline const FVector Foot(49559.983, 10419.434, 106.25);
	inline const FVector Street(49025.258, 10824.786, 92.15);
}
