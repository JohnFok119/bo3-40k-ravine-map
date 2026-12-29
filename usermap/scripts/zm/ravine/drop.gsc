// The drop: wall-running works here and nowhere else, falls do not hurt, and the ledges count in order.
// Every run starts on the north wall and ends on the south one. The south strip hangs over the start of the next run, so without
// a rule players could do a whole run on it and never cross (tried in the game): it lets go of anyone who has not been north.
// The ledges are structs written by mapgen/build_map.py. The arena waits for the level flag "descent_done", owned here.
// Not built yet (ravine-C3): with two or more players a fall downs you, crawling over the edge, the arena entrance.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm;

// The same numbers as mapgen/parts.py: the drop starts here and is the only thing east of it.
#define DROP_WEST		6400
#define LEDGE_REACH		40 // a player this close to a ledge's height stands on it

#namespace ravine_drop;

function main()
{
	SetDvar( "wallrun_enabled", 1 ); // the stock scripts have switched it off by now
	level.ravine_ledges = [];
	foreach ( ledge in struct::get_array( "drop_ledge", "targetname" ) )
	{
		level.ravine_ledges[ Int( ledge.script_int ) ] = ledge;
	}
	if ( !level flag::exists( "descent_done" ) )
	{
		level flag::init( "descent_done" );
	}
	zm::register_player_damage_callback( &no_fall_damage );
	callback::on_spawned( &on_spawned );

	level endon( "end_game" );
	level flag::wait_till( "initial_blackscreen_passed" );
	while ( !everybody_is_down() )
	{
		wait 0.25;
	}
	level flag::set( "descent_done" );
}

function everybody_is_down()
{
	living = 0;
	foreach ( player in GetPlayers() )
	{
		if ( player.sessionstate != "playing" )
		{
			continue;
		}
		living++;
		if ( !IsDefined( player.ravine_ledge ) || player.ravine_ledge < level.ravine_ledges.size - 1 )
		{
			return false;
		}
	}
	return living > 0;
}

function no_fall_damage( inflictor, attacker, damage, flags, means, weapon, point, dir, hit_loc, time )
{
	if ( means == "MOD_FALLING" && self.origin[ 0 ] > DROP_WEST )
	{
		return 0;
	}
	return -1; // no opinion
}

function on_spawned()
{
	self endon( "disconnect" );
	self notify( "ravine_drop" );
	self endon( "ravine_drop" );

	last = level.ravine_ledges.size - 1;
	self.ravine_ledge = 0; // the last ledge reached; 0 is the ravine floor
	self.ravine_falls = 0;
	allowed = false;
	started = false; // has been on the north wall since the last ledge
	self AllowWallRun( false );
	while ( true )
	{
		WAIT_SERVER_FRAME;
		inside = self.origin[ 0 ] > DROP_WEST;
		if ( inside != allowed )
		{
			allowed = inside;
			self AllowWallRun( inside );
		}
		if ( !inside )
		{
			// Already in the lower level, which only happens after the drop or by a developer jump.
			if ( self.origin[ 2 ] < level.ravine_ledges[ last ].origin[ 2 ] + 200 )
			{
				self.ravine_ledge = last;
			}
			continue;
		}
		if ( self IsWallRunning() )
		{
			if ( self GetWallRunWallNormal()[ 1 ] < 0 )
			{
				started = true;
			}
			else if ( !started )
			{
				self AllowWallRun( false );
			}
		}
		else if ( self IsOnGround() ) // asked second: a wall-runner counts as standing on the ground
		{
			started = false;
			self AllowWallRun( true );
			here = self ledge_here();
			if ( IsDefined( here ) && ( here == self.ravine_ledge + 1 || here == 0 ) )
			{
				self.ravine_ledge = here;
			}
		}
		// Too low for the next ledge in order, so it was missed. Below the last one the crack goes on.
		next = self.ravine_ledge + 1;
		if ( next > last )
		{
			next = last;
		}
		if ( self.origin[ 2 ] < level.ravine_ledges[ next ].origin[ 2 ] - LEDGE_REACH )
		{
			self fell();
		}
	}
}

function ledge_here()
{
	foreach ( i, ledge in level.ravine_ledges )
	{
		if ( Abs( self.origin[ 0 ] - ledge.origin[ 0 ] ) <= ledge.radius + 16 && Abs( self.origin[ 2 ] - ledge.origin[ 2 ] ) < LEDGE_REACH )
		{
			return i;
		}
	}
	return undefined;
}

function fell()
{
	self.ravine_falls++;
	self SetVelocity( ( 0, 0, 0 ) );
	if ( self.ravine_ledge == level.ravine_ledges.size - 1 ) // stepped off the last ledge, the drop is behind them
	{
		self SetOrigin( level.ravine_ledges[ self.ravine_ledge ].origin + ( 0, 0, 8 ) );
		return;
	}
	self.ravine_ledge = 0;
	self SetOrigin( ( DROP_WEST + 60, level.ravine_ledges[ 0 ].origin[ 1 ], 8 ) );
	self SetPlayerAngles( ( 0, 0, 0 ) );
	if ( GetPlayers().size == 1 )
	{
		self.health = 1; // never downed: without Quick Revive that ends a solo match
	}
}
