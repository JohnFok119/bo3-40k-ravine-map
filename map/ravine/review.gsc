function cut_review_spawn()
{
	level endon( "end_game" );
	for ( ;; )
	{
		players = GetPlayers();
		if ( players.size == 1 && IsAlive( players[0] ) )
		{
			players[0] thread cut_tour();
			return;
		}
		wait 0.25;
	}
}

function cut_tour()
{
	level endon( "end_game" );
	self endon( "disconnect" );
	self endon( "death" );
	wait 10;
	start = ( 320, 0, 4 );
	self SetOrigin( start );
	self SetPlayerAngles( ( 7, 0, 0 ) );
	rig = Spawn( "script_origin", start );
	rig.angles = ( 7, 0, 0 );
	self PlayerLinkToAbsolute( rig );
	self cut_set_light( 0 );
	wait 3;
	self cut_toggle_light();
	wait 3;
	rig MoveTo( ( 1660, 0, 4 ), 12, 1, 1 );
	rig RotateTo( ( 1, 27, 0 ), 4, 1, 1 );
	wait 5;
	rig RotateTo( ( -5, -36, 0 ), 6, 1, 1 );
	wait 8;
	self cut_toggle_light();
	wait 2;
	self cut_toggle_light();
	wait 2;
	rig RotateTo( ( -45, 0, 0 ), 3, 1, 1 );
	wait 3;
	rig RotateTo( ( 5, 0, 0 ), 3, 1, 1 );
	wait 3;
	rig MoveTo( ( 2970, 0, 4 ), 11, 1, 1 );
	wait 3;
	rig RotateTo( ( 1, 17, 0 ), 3, 1, 1 );
	wait 3;
	self cut_toggle_light();
	wait 2;
	self cut_toggle_light();
	wait 4;
	self Unlink();
	rig Delete();
	self SetOrigin( start );
	self SetPlayerAngles( ( 0, 0, 0 ) );
}
