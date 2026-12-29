// The drop: wall-running works here and nowhere else, falls do not hurt, and the ledges count in order.
// Every run starts on the north wall and ends on the south one. The south strip hangs over the start of the next run, so without
// a rule players could do a whole run on it and never cross (tried in the game): it lets go of anyone who has not been north.
// Falls: a lone player is back at the top with 1 health. With two or more you are downed near the edge of the drop, crawl over it
// and are set on the last ledge, still downed. Whoever is downed anywhere below the top floor goes there, so nobody is stranded.
// The arena entrance (mapgen/drop_things.py) opens once every living player is on the last ledge and stays open.
// No zombies spawn while all living players are in the drop; those left behind are taken by the stock zm_giant_cleanup_mgr.
// The ledges are structs written by mapgen/build_map.py. The arena waits for the level flag "descent_done", owned here.
#using scripts\codescripts\struct;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;
#using scripts\shared\laststand_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm;

// The same numbers as mapgen/parts.py: the drop starts here and is the only thing east of it.
#define DROP_WEST		6400
#define LEDGE_REACH		40 // a player this close to a ledge's height stands on it
// How far from the edge a player downed by a fall lies. Further is a longer crawl out of the bleed-out time.
#define EDGE_BACK		75
// The game stops a crawling player just short of an edge. From this close, pushing forward rolls them over it.
#define ROLL_FROM		45
#define ROLL_PATIENCE	500 // ms: if the push alone has not done it by then, they are set over the edge
#define GATE_SINK		300 // the arena entrance slides this far into the floor, its whole height
#define GATE_TIME		2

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

	gates = GetEntArray( "arena_entrance", "targetname" );
	foreach ( gate in gates )
	{
		gate DisconnectPaths();
	}
	level thread open_entrance( gates );
	level thread pause_spawns();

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

function open_entrance( gates )
{
	level flag::wait_till( "descent_done" );
	foreach ( gate in gates )
	{
		gate NotSolid();
		gate ConnectPaths();
		gate MoveTo( gate.origin - ( 0, 0, GATE_SINK ), GATE_TIME );
	}
}

// The nuke and host migration clear and set the same flag. Looking again and again instead of once copes with both: we only set
// it if it was us who cleared it.
function pause_spawns()
{
	level endon( "end_game" );
	level flag::wait_till( "initial_blackscreen_passed" );
	paused = false;
	while ( true )
	{
		wait 0.25;
		away = everybody_in_drop();
		if ( away && level flag::get( "spawn_zombies" ) )
		{
			level flag::clear( "spawn_zombies" );
			paused = true;
		}
		else if ( !away && paused )
		{
			level flag::set( "spawn_zombies" );
			paused = false;
		}
	}
}

function everybody_in_drop()
{
	living = 0;
	foreach ( player in GetPlayers() )
	{
		if ( player.sessionstate != "playing" )
		{
			continue;
		}
		living++;
		if ( player.origin[ 0 ] <= DROP_WEST )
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
		if ( self.sessionstate != "playing" ) // the dead watch from a camera that flies anywhere
		{
			continue;
		}
		inside = self.origin[ 0 ] > DROP_WEST;
		if ( inside != allowed )
		{
			allowed = inside;
			self.ravine_wallrun = inside; // for tools/fall_test.gsc: the game cannot be asked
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
		if ( self laststand::player_is_in_laststand() ) // no ledge is missed while downed
		{
			self downed_in_drop();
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

// On the top floor a downed player stays: the others can revive them there, or they crawl over the edge. From there they fall
// freely. Anywhere else below, a ledge in the middle or the crack under the last one, could be out of everybody's reach.
function downed_in_drop()
{
	last = level.ravine_ledges.size - 1;
	bottom = level.ravine_ledges[ last ];
	if ( self.origin[ 2 ] >= level.ravine_ledges[ 0 ].origin[ 2 ] - LEDGE_REACH )
	{
		self roll_over_edge();
		return;
	}
	if ( self at_bottom() )
	{
		self.ravine_ledge = last;
		return;
	}
	if ( self IsOnGround() || self.origin[ 2 ] < bottom.origin[ 2 ] - LEDGE_REACH )
	{
		self.ravine_ledge = last;
		self SetVelocity( ( 0, 0, 0 ) );
		self SetOrigin( bottom.origin + ( 0, 0, 8 ) );
	}
}

function roll_over_edge()
{
	top = level.ravine_ledges[ 0 ];
	edge = top.origin[ 0 ] + top.radius;
	if ( self.origin[ 0 ] < edge - ROLL_FROM || !self IsOnGround() || self GetNormalizedMovement()[ 0 ] < 0.3
		|| AnglesToForward( self GetPlayerAngles() )[ 0 ] < 0.5 )
	{
		self.ravine_rolls = undefined;
		return;
	}
	if ( !IsDefined( self.ravine_rolls ) )
	{
		self.ravine_rolls = GetTime();
	}
	if ( GetTime() - self.ravine_rolls > ROLL_PATIENCE )
	{
		self.ravine_rolls = undefined;
		self SetOrigin( ( edge + 24, self.origin[ 1 ], self.origin[ 2 ] + 2 ) );
	}
	self SetVelocity( ( 140, 0, 120 ) );
}

// The last ledge, and the way into the arena west of it and level with it: a fast last run ends against the closed entrance.
function at_bottom()
{
	bottom = level.ravine_ledges[ level.ravine_ledges.size - 1 ];
	return Abs( self.origin[ 2 ] - bottom.origin[ 2 ] ) < LEDGE_REACH && self.origin[ 0 ] <= bottom.origin[ 0 ] + bottom.radius + 16;
}

function ledge_here()
{
	if ( self at_bottom() )
	{
		return level.ravine_ledges.size - 1;
	}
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
	top = level.ravine_ledges[ 0 ];
	self SetPlayerAngles( ( 0, 0, 0 ) ); // facing the edge
	if ( GetPlayers().size == 1 )
	{
		self SetOrigin( ( DROP_WEST + 60, top.origin[ 1 ], 8 ) );
		// Never downed: without Quick Revive that ends a solo match. The last point of damage is a real one, or the game
		// starts healing at once.
		self.health = 2;
		self DoDamage( 1, self.origin );
		self.health = 1;
		return;
	}
	// Side by side, so two who fell together do not lie in each other.
	self SetOrigin( ( top.origin[ 0 ] + top.radius - EDGE_BACK, top.origin[ 1 ] + ( self GetEntityNumber() - 1.5 ) * 40, 8 ) );
	// Downed the way the stock out-of-bounds kill does it (_zm.gsc): more damage than they have, past any spawn protection.
	self DisableInvulnerability();
	self DoDamage( self.health + 1000, self.origin );
}
