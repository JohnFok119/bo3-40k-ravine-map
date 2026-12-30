// Only in the test map that tools/arena_test.py builds. Puts an unhurtable player in the dark arena, lets real zombies rise until
// the game's limit is alive, then kills them by script beside the awake box until all four are full. The rules are arena.gsc's own.
#using scripts\shared\ai\zombie_utility;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\ravine\arena;
#using scripts\zm\ravine\rounds;

#define FULL_CROWD		24
#define CROWD_WAIT		70000  // ms to wait for the crowd before the killing starts anyway
#define TEST_END		230000 // ms of game time after which the test gives up
#define STUCK_MS		10000
#define STUCK_MOVE		50
#define STUCK_MORE		15     // seconds more before it counts
#define STUCK_APART		150    // a zombie this close to the player may well stand still
#define STAND_OFF		110    // the player stands this far from the box, on the side of the arena's middle
#define NO_DEATH_MS		25000  // no zombie came near the box for this long: pretend a kill, and say so

#namespace arena_test;

function main()
{
	callback::on_spawned( &run );
}

function say( text )
{
	IPrintLnBold( "TEST " + text );
	wait 0.05;
}

function run()
{
	self endon( "disconnect" );
	self notify( "arena_test" );
	self endon( "arena_test" );
	level flag::wait_till( "initial_blackscreen_passed" );
	ravine_rounds::open_up_to( "arena" ); // a player in a closed area is killed
	self EnableInvulnerability();
	self FreezeControls( true ); // the runner holds the forward key
	say( "ready" );
	level.test_began = GetTime();
	level.test_stuck = 0;
	level.test_pools_most = 0;
	level.test_rose = 0;
	level.test_nearest_rise = 100000;

	say( "gate before " + GetEntArray( "library_gate", "targetname" ).size );
	level flag::set( "descent_done" );
	wait 0.5;
	self stand( level.ravine_arena_clearings[ "entrance" ].origin );
	order = "";
	foreach ( box in level.ravine_arena_boxes )
	{
		order += " " + box.name;
	}
	say( "order" + order );

	// Far more zombies than a first round has, and quickly.
	while ( level.zombie_total <= 0 && GetTime() - level.test_began < CROWD_WAIT )
	{
		wait 0.25;
	}
	level.zombie_total = 200;
	level.zombie_vars[ "zombie_spawn_delay" ] = 0.3;
	self thread watch_zombies();

	while ( zombie_utility::get_current_zombie_count() < FULL_CROWD && GetTime() - level.test_began < CROWD_WAIT )
	{
		wait 0.5;
	}
	say( "alive " + zombie_utility::get_current_zombie_count() + " rose " + level.test_rose + " nearest rise " + Int( level.test_nearest_rise ) );
	self look_at_eyes( 12 ); // before any kill, so nothing but the eyes gives light
	say( "pools before any kill " + level.ravine_arena_pools.size );

	self fill_boxes();

	wait 4; // the gate slides
	say( "cleared " + level flag::get( "dark_cleared" ) + " gate after " + GetEntArray( "library_gate", "targetname" ).size );
	say( "rose " + level.test_rose + " nearest rise " + Int( level.test_nearest_rise ) );
	say( "stuck " + level.test_stuck );
	say( "pools most " + level.test_pools_most );
	say( "seconds " + Int( ( GetTime() - level.test_began ) / 1000 ) );
	say( "done" );
}

// Turns to the nearest zombie in sight and says how far off it is, so the film can be read next to the log.
function look_at_eyes( seconds )
{
	until = GetTime() + seconds * 1000;
	last = 0;
	while ( GetTime() < until )
	{
		near = undefined;
		foreach ( zombie in zombie_utility::get_round_enemy_array() )
		{
			if ( IsAlive( zombie ) && !IS_TRUE( zombie.in_the_ground ) && ( !IsDefined( near ) || Distance( zombie.origin, self.origin ) < Distance( near.origin, self.origin ) )
				&& BulletTracePassed( self GetEye(), zombie GetEye(), false, zombie ) )
			{
				near = zombie;
			}
		}
		if ( IsDefined( near ) )
		{
			self SetPlayerAngles( VectorToAngles( near GetEye() - self GetEye() ) );
			if ( GetTime() - last > 2000 )
			{
				last = GetTime();
				say( "eyes at " + Int( Distance( near.origin, self.origin ) ) );
			}
		}
		WAIT_SERVER_FRAME;
	}
}

function stand( spot )
{
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( spot + ( 0, 0, 8 ) );
}

// The player is jumped to the next box instead of walking there. The zombies left behind would need a minute to follow and fill
// the game's limit, so they go, far from any box, and new ones rise as they would around a player who walked.
function leave_the_crowd()
{
	foreach ( zombie in zombie_utility::get_round_enemy_array() )
	{
		if ( IsAlive( zombie ) )
		{
			zombie DoDamage( zombie.health + 1000, zombie.origin );
		}
	}
}

function fill_boxes()
{
	while ( level.ravine_arena_turn < level.ravine_arena_boxes.size && GetTime() - level.test_began < TEST_END )
	{
		turn = level.ravine_arena_turn;
		box = level.ravine_arena_boxes[ turn ];
		to = level.ravine_arena_clearings[ "c3" ].origin - box.origin; // towards the middle of the arena
		if ( Length( to ) < 100 )
		{
			to = level.ravine_arena_clearings[ "c6" ].origin - box.origin;
		}
		if ( turn )
		{
			self leave_the_crowd();
		}
		// The box in view with its whole room behind it, so the film shows from where they come.
		self stand( box.origin + VectorNormalize( ( to[ 0 ], to[ 1 ], 0 ) ) * STAND_OFF );
		self SetPlayerAngles( ( 8, VectorToAngles( ( 0 - to[ 0 ], 0 - to[ 1 ], 0 ) )[ 1 ], 0 ) );
		say( "box " + ( turn + 1 ) + " " + box.name + " awake at " + box.origin );
		kills = 0;
		last = GetTime();
		while ( level.ravine_arena_turn == turn && GetTime() - level.test_began < TEST_END )
		{
			victim = undefined;
			foreach ( zombie in zombie_utility::get_round_enemy_array() )
			{
				// Only one that has finished rising and walked up to the box.
				if ( IsAlive( zombie ) && !IS_TRUE( zombie.in_the_ground ) && Distance2D( zombie.origin, box.origin ) < 300
					&& ravine_arena::in_arena( zombie.origin ) )
				{
					victim = zombie;
					break;
				}
			}
			if ( IsDefined( victim ) )
			{
				victim DoDamage( victim.health + 1000, victim.origin );
				kills++;
				last = GetTime();
			}
			else if ( GetTime() - last > NO_DEATH_MS )
			{
				ravine_arena::fake_kill( box.origin );
				say( "no zombie came, pretended a kill at " + box.name );
				last = GetTime() - NO_DEATH_MS + 1000;
			}
			wait 0.5;
			if ( level.ravine_arena_pools.size > level.test_pools_most )
			{
				level.test_pools_most = level.ravine_arena_pools.size;
			}
		}
		say( "box " + box.name + " kills by script " + kills + " counted " + box.kills + " turn " + level.ravine_arena_turn
			+ " pools " + level.ravine_arena_pools.size + " alive " + zombie_utility::get_current_zombie_count() );
	}
}

// Every zombie: how far off it rose, and whether it ever stands still away from the player.
function watch_zombies()
{
	self endon( "disconnect" );
	while ( true )
	{
		foreach ( zombie in zombie_utility::get_round_enemy_array() )
		{
			if ( IsAlive( zombie ) && !IsDefined( zombie.test_seen ) && IsDefined( zombie.spawn_point ) )
			{
				zombie.test_seen = true;
				apart = Distance2D( zombie.spawn_point.origin, self.origin );
				level.test_rose++;
				if ( apart < level.test_nearest_rise )
				{
					level.test_nearest_rise = apart;
				}
				IPrintLnBold( "TEST rise " + level.test_rose + " from player " + Int( apart ) );
				zombie thread watch_stuck( self );
			}
		}
		wait 0.25;
	}
}

function watch_stuck( player )
{
	self endon( "death" );
	wait 4; // rising
	while ( true )
	{
		from = self.origin;
		wait STUCK_MS / 1000;
		if ( Distance( self.origin, from ) < STUCK_MOVE && Distance( self.origin, player.origin ) > STUCK_APART )
		{
			// The player is jumped about, so a zombie may lose its way for a moment. Stuck is one that does not go on.
			spot = self.origin;
			IPrintLnBold( "TEST standing still: " + self.origin );
			for ( i = 0; i < STUCK_MORE && Distance( self.origin, spot ) < STUCK_MOVE; i++ )
			{
				wait 1;
			}
			if ( i == STUCK_MORE )
			{
				level.test_stuck++;
				IPrintLnBold( "TEST stuck zombie at " + self.origin );
				return;
			}
			IPrintLnBold( "TEST went on after " + ( i + STUCK_MS / 1000 ) + " s" );
		}
	}
}
