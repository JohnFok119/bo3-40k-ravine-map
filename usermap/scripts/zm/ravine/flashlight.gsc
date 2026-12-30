// The flashlight: tap Use twice to switch it on or off. Ricky's (map/ravine/flashlight.gsc), brought into this map.
// In the dark arena it is off and stays off; outside it, it is as the player last left it.
#using scripts\shared\callbacks_shared;
#using scripts\shared\clientfield_shared;
#using scripts\shared\system_shared;

#insert scripts\shared\shared.gsh;
#insert scripts\shared\version.gsh;

#using scripts\zm\_zm_zonemgr;

#define DARK_ZONE		"arena_zone"
// A tap is short, so holding Use to buy or revive never counts.
#define TAP_HELD		250 // ms: the longest a tap lasts
#define TAP_APART		400 // ms: the longest from one tap's press to the next one's

#namespace ravine_flashlight;

// The game only takes new client fields while it loads its systems, before the map's own main().
REGISTER_SYSTEM( "ravine_flashlight", &__init__, undefined )

function __init__()
{
	clientfield::register( "toplayer", "ravine_flashlight", VERSION_SHIP, 1, "int" );
	callback::on_spawned( &on_spawned );
}

function on_spawned()
{
	self endon( "disconnect" );
	self notify( "ravine_flashlight" );
	self endon( "ravine_flashlight" );
	level endon( "end_game" );

	self.ravine_light = false; // what the player wants
	shown = false;
	self clientfield::set_to_player( "ravine_flashlight", 0 );
	held = false;
	pressed_at = 0;
	first_tap = undefined; // when the first of two taps was pressed
	while ( IsAlive( self ) )
	{
		zone = self zm_zonemgr::get_player_zone();
		dark = ( IsDefined( zone ) && zone == DARK_ZONE );
		pressed = self UseButtonPressed();
		now = GetTime();
		if ( pressed && !held )
		{
			pressed_at = now;
		}
		else if ( !pressed && held )
		{
			if ( now - pressed_at > TAP_HELD || dark )
			{
				first_tap = undefined;
			}
			else if ( IsDefined( first_tap ) && pressed_at - first_tap <= TAP_APART )
			{
				self.ravine_light = !self.ravine_light;
				first_tap = undefined;
			}
			else
			{
				first_tap = pressed_at;
			}
		}
		held = pressed;

		lit = ( self.ravine_light && !dark );
		if ( lit != shown )
		{
			shown = lit;
			self clientfield::set_to_player( "ravine_flashlight", ( lit ? 1 : 0 ) );
		}
		WAIT_SERVER_FRAME;
	}
	self clientfield::set_to_player( "ravine_flashlight", 0 );
}
