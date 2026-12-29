// The flashlight's beam on each player's own machine. Ricky's (map/ravine/flashlight.csc), brought into this map.
#using scripts\shared\clientfield_shared;

#insert scripts\shared\shared.gsh;
#insert scripts\shared\version.gsh;

#define FX_BEAM			"ravine/flashlight"

#precache( "client_fx", FX_BEAM );

#namespace ravine_flashlight;

function main()
{
	clientfield::register( "toplayer", "ravine_flashlight", VERSION_SHIP, 1, "int", &changed, !CF_HOST_ONLY, CF_CALLBACK_ZERO_ON_NEW_ENT );
}

function changed( localClientNum, oldVal, newVal, bNewEnt, bInitialSnap, fieldName, bWasTimeJump )
{
	if ( IsDefined( self.ravine_beam ) )
	{
		DeleteFX( localClientNum, self.ravine_beam );
		self.ravine_beam = undefined;
	}
	if ( newVal )
	{
		self.ravine_beam = PlayFXOnCamera( localClientNum, FX_BEAM, ( 10, -3, -4 ), ( 1, 0, -0.05 ), ( 0.05, 0, 1 ) );
	}
}
