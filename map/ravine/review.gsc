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
	self SetPlayerAngles( ( 2, 0, 0 ) );
	rig = Spawn( "script_origin", start );
	rig.angles = ( 2, 0, 0 );
	self PlayerLinkToAbsolute( rig );
	self cut_set_light( 0 );
	rig MoveTo( ( 1280, 0, 4 ), 7, 1, 1 );
	wait 7;
	for ( beam = 0; beam <= 1; beam++ )
	{
		self cut_set_light( beam );
		wait 2;
		rig RotateYaw( 180, 6, 1, 1 );
		wait 9;
		rig RotateYaw( 180, 6, 1, 1 );
		wait 7;
	}
	self Unlink();
	rig Delete();
	self SetOrigin( start );
	self SetPlayerAngles( ( 0, 0, 0 ) );
}
