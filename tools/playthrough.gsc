// Only in the test map that tools/playthrough.py builds. Plays the whole map from the landing zone into the boss room and can be
// filmed: it walks, aims and shoots real zombies, buys things the stock way, wall-runs down the drop, fills the soul boxes and
// opens the boss door. Running, jumping and shooting are the game's own, driven by the keys playthrough.py presses.
// The player cannot be hurt, has points from the start, and rounds 2 to 9 are skipped, or the film would last an hour.
#using scripts\codescripts\struct;
#using scripts\shared\ai\zombie_utility;
#using scripts\shared\callbacks_shared;
#using scripts\shared\flag_shared;

#insert scripts\shared\shared.gsh;

#using scripts\zm\_zm;
#using scripts\zm\_zm_score;
#using scripts\zm\_zm_weapons;

#using scripts\zm\ravine\arena;
#using scripts\zm\ravine\drop_test;
#using scripts\zm\ravine\rounds;

#define KILLS_PER_STAGE		6
#define STAGE_LIMIT			45000	// ms; a stage that takes longer is left, and that is reported
#define BOX_LIMIT			120000
#define BESIDE_BOX			110		// where to stand to fill a box
#define TEST_LIMIT			800		// seconds
#define FIRST_PART			__PART__	// 0 landing, 1 wreckage, 2 cliff, 3 drop, 4 arena, 5 hall

#namespace playthrough;

function main()
{
	callback::on_spawned( &run );
}

function note( text )
{
	line = Int( ( GetTime() - level.test_began ) / 1000 ) + " s " + text;
	self.lines[ self.lines.size ] = line;
}

function finish( verdict )
{
	self notify( "playthrough_over" );
	self SetMoveSpeedScale( 0 );
	note( verdict );
	foreach ( line in self.lines ) // at the end, so the text is not in the film
	{
		IPrintLnBold( "TEST " + line );
		wait 0.05;
	}
	IPrintLnBold( "TEST done" );
}

function time_limit()
{
	self endon( "playthrough_over" );
	wait TEST_LIMIT;
	self thread finish( "FAIL time limit at " + self.origin );
}

function run()
{
	self endon( "disconnect" );
	self notify( "playthrough" );
	self endon( "playthrough" );
	self endon( "playthrough_over" );
	level.test_began = GetTime();
	self.lines = [];
	self.helped = 0;
	self.fired = false;
	level flag::wait_till( "initial_blackscreen_passed" );
	self EnableInvulnerability();
	self AllowJump( false );
	self zm_score::add_to_player_score( 60000 );
	places = Array( "landing", "wreckage", "cliff", "pit", "arena", "hall" );
	if ( FIRST_PART > 0 )
	{
		if ( FIRST_PART > 2 )
		{
			zm::set_round_number( 10 ); // nobody gets down there earlier
		}
		ravine_rounds::open_up_to( places[ FIRST_PART ] );
	}
	IPrintLnBold( "TEST ready" );
	while ( self GetNormalizedMovement()[ 0 ] < 0.5 )
	{
		WAIT_SERVER_FRAME;
	}
	level.test_began = GetTime();
	self thread time_limit();
	self thread endless_ammo();
	self check_floor();

	if ( FIRST_PART <= 2 )
	{
		self ravine();
	}
	if ( FIRST_PART <= 3 )
	{
		self drop();
	}
	if ( FIRST_PART <= 4 )
	{
		if ( FIRST_PART == 4 )
		{
			self put( level.ravine_ledges[ level.ravine_ledges.size - 1 ].origin );
		}
		self dark_arena();
	}
	if ( FIRST_PART == 5 )
	{
		self put( ( 2700, 0, -1800 ) );
	}
	self hall();
	self thread finish( "PASS from landing zone to boss room, helped " + self.helped + " times, own shots " + self.fired );
}

// Every place a zombie comes from has to lie on the floor the game lets zombies walk on.
function check_floor()
{
	good = 0;
	spots = ArrayCombine( struct::get_array( "riser_location", "script_noteworthy" ), struct::get_array( "arena_clearing", "targetname" ), false, false );
	foreach ( spot in spots )
	{
		on_it = GetClosestPointOnNavMesh( spot.origin, 60 );
		if ( IsDefined( on_it ) )
		{
			good++;
		}
		else
		{
			note( "FAIL no walkable floor at " + spot.origin );
		}
	}
	note( good + " of " + spots.size + " zombie spots have walkable floor" );
}

// ------------------------------------------------------------------------------------------------- the areas

function ravine()
{
	self give_gun( "ar_standard" );
	starts = Array( 700, 2150, 3900 );
	flags = Array( "barrier_a", "barrier_b", "pit_open" );
	for ( i = FIRST_PART; i < 3; i++ )
	{
		self go_to( ( starts[ i ], middle_of_ravine( starts[ i ] ), 0 ), 8000 );
		if ( i == 1 )
		{
			self buy_machine( "specialty_armorvest" );
		}
		if ( i == 2 )
		{
			self buy_machine( "specialty_fastreload" );
			// Rounds 2 to 9 are left out. This round now counts as the tenth, so its end opens the pit gate.
			zm::set_round_number( 10 );
			level.zombie_total = KILLS_PER_STAGE;
		}
		self fight( KILLS_PER_STAGE, STAGE_LIMIT, undefined );
		if ( i < 2 )
		{
			self buy_barrier( flags[ i ] );
		}
	}
	note( "gate before the round ends " + level flag::get( "pit_open" ) );
	self end_round();
	note( "gate after the round ended " + level flag::get( "pit_open" ) );
	self follow_ravine_to( 6300 );
}

function end_round()
{
	level.zombie_total = 0;
	began = GetTime();
	while ( !level flag::get( "pit_open" ) && GetTime() - began < 40000 )
	{
		victim = self target( undefined );
		if ( IsDefined( victim ) )
		{
			self shoot_at( victim );
		}
		else
		{
			WAIT_SERVER_FRAME;
		}
		level.zombie_total = 0;
	}
}

function drop()
{
	if ( FIRST_PART == 3 )
	{
		self put( ( 6300, -25, 0 ) );
	}
	self SetMoveSpeedScale( 1 );
	self go_to( ( 6480, -25, 0 ), 6000 );
	self.ravine_falls = 0;
	for ( tries = 1; tries <= 5 && self.ravine_ledge < level.ravine_ledges.size - 1; tries++ )
	{
		self drop_test::descend( 45 );
		note( "wall-run try " + tries + " reached ledge " + self.ravine_ledge );
	}
	self AllowJump( false );
	if ( self.ravine_ledge < level.ravine_ledges.size - 1 )
	{
		note( "FAIL the drop" );
		self put( level.ravine_ledges[ level.ravine_ledges.size - 1 ].origin );
	}
}

function dark_arena()
{
	self give_gun( "ar_standard" );
	level flag::wait_till( "descent_done" );
	wait 2.5; // the entrance slides
	note( "entrance open" );
	self go_to( level.ravine_arena_clearings[ "entrance" ].origin, 8000 );
	here = "entrance";
	while ( level.ravine_arena_turn < level.ravine_arena_boxes.size )
	{
		turn = level.ravine_arena_turn;
		box = level.ravine_arena_boxes[ turn ];
		note( "box " + ( turn + 1 ) + " is " + box.name );
		here = self travel( here );
		began = GetTime();
		while ( level.ravine_arena_turn == turn && GetTime() - began < BOX_LIMIT )
		{
			victim = self target( box );
			if ( IsDefined( victim ) )
			{
				self shoot_at( victim );
			}
			else
			{
				self look_round( 3 );
				WAIT_SERVER_FRAME;
			}
		}
		note( "box " + box.name + " has " + box.kills + ( level.ravine_arena_turn > turn ? " full" : " FAIL not full" ) );
		if ( level.ravine_arena_turn == turn )
		{
			// The hall is still shut, and the game kills a player in a shut zone.
			self thread finish( "FAIL a box did not fill" );
			return;
		}
		here = box.name;
	}
	self travel( here );
	note( "library gate open " + level flag::get( "dark_cleared" ) );
}

// Along the paths to the clearing of the awake box, or to the gate once all are full.
function travel( here )
{
	for ( steps = 0; steps < 8; steps++ )
	{
		to_go = ravine_arena::walk_distances();
		if ( to_go[ here ] == 0 )
		{
			break;
		}
		best = undefined;
		least = undefined;
		foreach ( way in StrTok( level.ravine_arena_clearings[ here ].script_string, " " ) )
		{
			total = Distance( level.ravine_arena_clearings[ here ].origin, level.ravine_arena_clearings[ way ].origin ) + to_go[ way ];
			if ( !IsDefined( least ) || total < least )
			{
				least = total;
				best = way;
			}
		}
		here = best;
		self go_to( beside_box( here ), 9000 );
	}
	return here;
}

// A box may stand in the middle of a clearing, so the way leads past it on the side the player comes from.
function beside_box( name )
{
	middle = level.ravine_arena_clearings[ name ].origin;
	away = self.origin - middle;
	aside = VectorNormalize( ( away[ 0 ], away[ 1 ], 0 ) );
	return middle + aside * BESIDE_BOX;
}

function hall()
{
	self go_to( ( 2350, 0, -1800 ), 8000 );
	self go_to( ( 2150, 0, -1800 ), 8000 );
	note( "in the hall" );
	self go_to( ( 1950, 60, -1800 ), 8000 );
	foreach ( perk in Array( "specialty_armorvest", "specialty_quickrevive", "specialty_staminup", "specialty_doubletap2" ) )
	{
		self buy_machine( perk );
	}
	self go_to( ( 760, -100, -1800 ), 9000 );
	before = self.score;
	trigger = GetEnt( "ravine_ammo", "targetname" );
	trigger notify( "trigger", self );
	wait 0.5;
	note( "ammo cost " + ( before - self.score ) );
	zombies_inside = 0;
	foreach ( zombie in zombie_utility::get_round_enemy_array() )
	{
		if ( zombie.origin[ 0 ] < 2280 && zombie.origin[ 2 ] < -1700 )
		{
			zombies_inside++;
		}
	}
	note( "zombies in the hall " + zombies_inside );
	circle = struct::get( "ready_circle", "targetname" );
	self go_to( circle.origin, 6000 );
	self stand( 7 );
	note( "boss door open " + level flag::get( "boss_started" ) );
	wait 3;
	self go_to( ( 260, 0, -1950 ), 8000 );
	self go_to( ( -340, 0, -2100 ), 8000 );
	self stand( 3 );
	self go_to( ( -1150, -330, -2100 ), 9000 );
	began = GetTime();
	while ( GetTime() - began < 7000 )
	{
		self SetMoveSpeedScale( 0 );
		self turn_to( ( -1760, 0, -1550 ), 2 );
		WAIT_SERVER_FRAME;
	}
	note( "boss door locked " + level flag::get( "boss_door_locked" ) );
}

// ------------------------------------------------------------------------------------------------- walking

function middle_of_ravine( x )
{
	best = undefined;
	least = 100000;
	foreach ( spot in struct::get_array( "ravine_walk", "targetname" ) )
	{
		if ( spot.origin[ 2 ] == 0 && Abs( spot.origin[ 0 ] - x ) < least )
		{
			least = Abs( spot.origin[ 0 ] - x );
			best = spot.origin[ 1 ];
		}
	}
	return best;
}

function follow_ravine_to( x )
{
	while ( self.origin[ 0 ] < x - 60 )
	{
		next = self.origin[ 0 ] + 320;
		if ( next > x )
		{
			next = x;
		}
		self go_to( ( next, middle_of_ravine( next ), 0 ), 6000 );
	}
}

// Walks there by itself and shoots what stands in the way. Reports it when it had to be put there.
function go_to( spot, limit )
{
	self go_round_boxes( spot, limit );
	self walk_to( spot, limit );
}

// If a soul box stands in the straight way to the spot, past its side first.
function go_round_boxes( spot, limit )
{
	if ( !IsDefined( level.ravine_arena_boxes ) )
	{
		return;
	}
	way = spot - self.origin;
	far = Length( ( way[ 0 ], way[ 1 ], 0 ) );
	ahead = VectorNormalize( ( way[ 0 ], way[ 1 ], 0 ) );
	left = ( 0 - ahead[ 1 ], ahead[ 0 ], 0 );
	foreach ( box in level.ravine_arena_boxes )
	{
		to = box.origin - self.origin;
		off = VectorDot( to, left );
		along = VectorDot( to, ahead );
		if ( along > 0 && along < far && Abs( off ) < 60 && Abs( to[ 2 ] ) < 100 )
		{
			self walk_to( box.origin - left * ( off > 0 ? BESIDE_BOX : 0 - BESIDE_BOX ), limit );
			return;
		}
	}
}

function walk_to( spot, limit )
{
	self SetMoveSpeedScale( 1 );
	began = GetTime();
	while ( true )
	{
		to = spot - self.origin;
		if ( Length( ( to[ 0 ], to[ 1 ], 0 ) ) < 45 )
		{
			return;
		}
		if ( GetTime() - began > limit )
		{
			self.helped++;
			note( "helped from " + self.origin + " to " + spot );
			self put( spot );
			return;
		}
		blocker = self target( undefined );
		if ( IsDefined( blocker ) && Distance( blocker.origin, self.origin ) < 160 )
		{
			self shoot_at( blocker );
			began += 700;
			self SetMoveSpeedScale( 1 );
			continue;
		}
		off = self turn_to( ( spot[ 0 ], spot[ 1 ], self GetEye()[ 2 ] ), 14 );
		self SetMoveSpeedScale( ( off > 50 ? 0.05 : 1 ) ); // turn first, or it runs a wide curve into a wall
		WAIT_SERVER_FRAME;
	}
}

function put( spot )
{
	self SetVelocity( ( 0, 0, 0 ) );
	self SetOrigin( spot + ( 0, 0, 8 ) );
	WAIT_SERVER_FRAME;
}

function stand( seconds )
{
	self SetMoveSpeedScale( 0 );
	wait seconds;
	self SetMoveSpeedScale( 1 );
}

function turn_to( spot, most )
{
	want = VectorToAngles( spot - self GetEye() );
	have = self GetPlayerAngles();
	yaw = drop_test::math_limit( AngleClamp180( want[ 1 ] - have[ 1 ] ), most );
	pitch = drop_test::math_limit( AngleClamp180( want[ 0 ] - have[ 0 ] ), most );
	self SetPlayerAngles( ( have[ 0 ] + pitch, have[ 1 ] + yaw, 0 ) );
	return Abs( AngleClamp180( want[ 1 ] - have[ 1 ] ) ) + Abs( AngleClamp180( want[ 0 ] - have[ 0 ] ) );
}

function look_round( speed )
{
	self SetMoveSpeedScale( 0 );
	self SetPlayerAngles( ( 4, self GetPlayerAngles()[ 1 ] + speed, 0 ) );
}

// ------------------------------------------------------------------------------------------------- fighting

function fight( kills, limit, box )
{
	self SetMoveSpeedScale( 0 );
	began = GetTime();
	done = 0;
	while ( done < kills && GetTime() - began < limit )
	{
		victim = self target( box );
		if ( IsDefined( victim ) )
		{
			if ( self shoot_at( victim ) )
			{
				done++;
			}
		}
		else
		{
			WAIT_SERVER_FRAME;
		}
	}
	note( "killed " + done + " near " + Int( self.origin[ 0 ] ) + " in " + Int( ( GetTime() - began ) / 1000 ) + " s, round " + level.round_number );
}

// The nearest zombie in sight that has finished rising. With a box: only one whose death counts for it.
function target( box )
{
	eye = self GetEye();
	best = undefined;
	least = 1400;
	foreach ( zombie in zombie_utility::get_round_enemy_array() )
	{
		if ( !IsAlive( zombie ) || IS_TRUE( zombie.in_the_ground ) )
		{
			continue;
		}
		if ( IsDefined( box ) && Distance2D( zombie.origin, box.origin ) > 330 )
		{
			continue;
		}
		apart = Distance( zombie.origin, self.origin );
		if ( apart < least && BulletTracePassed( eye, zombie.origin + ( 0, 0, 50 ), false, zombie ) )
		{
			least = apart;
			best = zombie;
		}
	}
	return best;
}

// Turns to it and keeps firing until it is dead, for at most four seconds. True if it died.
function shoot_at( zombie )
{
	self SetMoveSpeedScale( 0 );
	began = GetTime();
	last = 0;
	while ( IsAlive( zombie ) && GetTime() - began < 4000 )
	{
		off = self turn_to( zombie.origin + ( 0, 0, 52 ), 16 );
		if ( self AttackButtonPressed() )
		{
			self.fired = true;
		}
		// If the mouse button does not reach the game, the script fires the gun in hand instead.
		if ( off < 8 && !self.fired && GetTime() - last > 110 )
		{
			last = GetTime();
			forward = AnglesToForward( self GetPlayerAngles() );
			MagicBullet( self GetCurrentWeapon(), self GetEye() + forward * 20, zombie.origin + ( 0, 0, 52 ), self );
		}
		WAIT_SERVER_FRAME;
	}
	return !IsAlive( zombie );
}

function give_gun( name )
{
	weapon = GetWeapon( name );
	if ( !self HasWeapon( weapon ) )
	{
		self zm_weapons::weapon_give( weapon );
	}
	self SwitchToWeapon( weapon );
}

function endless_ammo()
{
	self endon( "disconnect" );
	self endon( "playthrough_over" );
	while ( true )
	{
		weapon = self GetCurrentWeapon();
		if ( IsDefined( weapon ) && self HasWeapon( weapon ) )
		{
			self GiveMaxAmmo( weapon );
		}
		wait 5;
	}
}

// ------------------------------------------------------------------------------------------------- buying

function buy_barrier( flag_name )
{
	foreach ( trig in GetEntArray( "zombie_debris", "targetname" ) )
	{
		if ( trig.script_flag == flag_name )
		{
			before = self.score;
			spot = trig.origin;
			self go_to( ( spot[ 0 ] - 90, middle_of_ravine( spot[ 0 ] ), 0 ), 9000 );
			self stand( 1 );
			trig notify( "trigger", self, true );
			wait 1;
			note( flag_name + " cost " + ( before - self.score ) + " open " + level flag::get( flag_name ) );
			return;
		}
	}
	note( "FAIL no trigger for " + flag_name );
}

// Walks up to the nearest machine of this perk and buys it.
function buy_machine( perk )
{
	best = undefined;
	least = 100000;
	foreach ( trig in GetEntArray( "zombie_vending", "targetname" ) )
	{
		apart = Distance( trig.origin, self.origin );
		if ( IsDefined( trig.script_noteworthy ) && trig.script_noteworthy == perk && apart < least )
		{
			least = apart;
			best = trig;
		}
	}
	if ( !IsDefined( best ) )
	{
		note( "FAIL no machine for " + perk );
		return;
	}
	floor = ( best.origin[ 2 ] < -1000 ? -1800 : 0 );
	middle = ( floor < 0 ? 0 : middle_of_ravine( best.origin[ 0 ] ) );
	side = ( best.origin[ 1 ] > middle ? 1 : -1 );
	self go_to( ( best.origin[ 0 ], best.origin[ 1 ] - side * 75, floor ), 9000 );
	self SetMoveSpeedScale( 0 );
	for ( i = 0; i < 14; i++ )
	{
		self turn_to( best.origin, 14 );
		WAIT_SERVER_FRAME;
	}
	before = self.score;
	best notify( "trigger", self );
	wait 4; // drinking
	note( perk + " cost " + ( before - self.score ) + " has it " + self HasPerk( perk ) );
}
